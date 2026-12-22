/*
 * Cinepak.cs - Cinepak ('cvid') decoder, the format of the game's movies.
 * Part of an unofficial fan translation. Original code; C# 5, .NET Framework 4, no dependencies.
 *
 * The format (all numbers big-endian):
 *   frame   u8 flags (bit 0: the codebooks of the frame before stay valid), u24 length, u16 width, height, strips
 *   strip   u16 id (0x1000 every block is sent, 0x1100 blocks may be skipped), u16 length, u16 y1, x1, y2, x2.
 *           y1 = 0: the strip follows the one above it and y2 is its height. Without flag bit 0 every strip after
 *           the first starts with the codebooks of the strip before it.
 *   chunk   u16 id, u16 length, data; ids:
 *     0x2000 / 0x2200   codebook V4 / V1 from entry 0 on; an entry is 2x2 pixels: four Y, one U, one V (signed)
 *     0x2100 / 0x2300   the same, but only entries whose bit is set (u32 of bits before every 32 entries)
 *     +0x0400           entries without colour (four Y)
 *     0x3000            blocks of 4x4 pixels, left to right, top to bottom; u32 of bits before every 32 blocks:
 *                       1 = four V4 entries (each 2x2 pixels), 0 = one V1 entry (each of its pixels 2x2 large)
 *     0x3100            the same with a bit "sent" before it (0: the block stays as it was, no second bit)
 *     0x3200            V1 entries only, no bits
 *   colour  R = Y + 2V, G = Y - U/2 - V, B = Y + 2U
 */
using System;
using System.IO;
using System.Text;

namespace EnglishSetup.Video
{
    public sealed class CinepakDecoder
    {
        public const int MaxStrips = 32;
        public readonly int Width, Height;
        /// <summary>The picture: top-down RGB24. Callers may draw into it; later frames build on it.</summary>
        public readonly byte[] Rgb;

        /// <summary>How each block was last sent: 0 not yet, 1 one V1 entry, 4 four V4 entries; and those entries as sent.</summary>
        public readonly byte[] Kinds, Entries;

        /// <summary>Two codebooks (0 = V4, 1 = V1) of 256 entries: as R, G, B of 4 pixels, and as sent.</summary>
        internal sealed class Books
        {
            public readonly byte[][] Rgb = { new byte[256 * 12], new byte[256 * 12] }, Sent = { new byte[256 * 6], new byte[256 * 6] };
            public readonly bool[][] Known = { new bool[256], new bool[256] };

            public void CopyFrom(Books b)
            {
                for (int k = 0; k < 2; k++)
                {
                    Buffer.BlockCopy(b.Rgb[k], 0, Rgb[k], 0, 256 * 12);
                    Buffer.BlockCopy(b.Sent[k], 0, Sent[k], 0, 256 * 6);
                    Array.Copy(b.Known[k], Known[k], 256);
                }
            }
        }
        internal readonly Books[] Strips = new Books[MaxStrips];

        public CinepakDecoder(int width, int height)
        {
            if (width <= 0 || height <= 0 || width % 4 != 0 || height % 4 != 0) throw new InvalidDataException("unexpected Cinepak size");
            Width = width; Height = height; Rgb = new byte[width * height * 3];
            Kinds = new byte[width * height / 16]; Entries = new byte[width * height / 16 * 24];
        }

        public static bool IsCinepak(byte[] bih)
        {
            return bih != null && bih.Length >= 20 && Encoding.ASCII.GetString(bih, 16, 4).ToUpperInvariant() == "CVID";
        }

        internal static int U16(byte[] d, int p) { return d[p] << 8 | d[p + 1]; }
        internal static uint U32(byte[] d, int p) { return (uint)(d[p] << 24 | d[p + 1] << 16 | d[p + 2] << 8 | d[p + 3]); }

        /// <summary>Decode one frame over the previous one; false if there is no picture in it. Throws on damaged data.</summary>
        public bool Decode(byte[] d)
        {
            if (d.Length < 10) return false;
            bool keep = (d[0] & 1) != 0;
            int n = U16(d, 8), p = 10, y0 = 0;
            if (U16(d, 4) != Width || U16(d, 6) != Height || n > MaxStrips) throw new InvalidDataException("damaged Cinepak frame");
            for (int s = 0; s < n; s++)
            {
                if (p + 12 > d.Length) throw new InvalidDataException("cut Cinepak frame");
                int end = p + U16(d, p + 2), y1 = U16(d, p + 4), x1 = U16(d, p + 6), y2 = U16(d, p + 8), x2 = U16(d, p + 10);
                if (y1 == 0) { y1 = y0; y2 += y0; }
                if (end > d.Length || end < p + 12 || y2 > Height || x2 > Width || (x1 | x2 | y1 | y2) % 4 != 0)
                    throw new InvalidDataException("damaged Cinepak strip");
                if (Strips[s] == null) Strips[s] = new Books();
                if (s > 0 && !keep) Strips[s].CopyFrom(Strips[s - 1]);
                for (p += 12; p + 4 <= end; )
                {
                    int id = U16(d, p) >> 8, size = U16(d, p + 2);
                    if (size < 4 || p + size > end) throw new InvalidDataException("damaged Cinepak chunk");
                    if (id >= 0x20 && id <= 0x27) ReadBook(d, p + 4, p + size, Strips[s], id >> 1 & 1, (id & 4) == 0, (id & 1) != 0);
                    else if (id >= 0x30 && id <= 0x32) ReadBlocks(d, p + 4, p + size, Strips[s], id - 0x30, x1, y1, x2, y2);
                    p += size;
                }
                p = end;
                y0 = y2;
            }
            return true;
        }

        static void ReadBook(byte[] d, int p, int end, Books books, int which, bool colour, bool some)
        {
            byte[] book = books.Rgb[which], sentAs = books.Sent[which];
            int size = colour ? 6 : 4;
            uint bits = 0;
            for (int i = 0; i < 256; i++)
            {
                if (some)
                {
                    if ((i & 31) == 0)
                    {
                        if (p + 4 > end) return;
                        bits = U32(d, p); p += 4;
                    }
                    bool sent = (bits & 0x80000000u) != 0;
                    bits <<= 1;
                    if (!sent) continue;
                }
                if (p + size > end) return;
                int u = colour ? (sbyte)d[p + 4] : 0, v = colour ? (sbyte)d[p + 5] : 0;
                for (int k = 0; k < 4; k++) { ToRgb(d[p + k], u, v, book, i * 12 + k * 3); sentAs[i * 6 + k] = d[p + k]; }
                sentAs[i * 6 + 4] = (byte)u; sentAs[i * 6 + 5] = (byte)v;
                books.Known[which][i] = true;
                p += size;
            }
        }

        internal static void ToRgb(int y, int u, int v, byte[] rgb, int o)
        {
            int r = y + 2 * v, g = y - u / 2 - v, b = y + 2 * u;
            rgb[o] = (byte)(r < 0 ? 0 : r > 255 ? 255 : r);
            rgb[o + 1] = (byte)(g < 0 ? 0 : g > 255 ? 255 : g);
            rgb[o + 2] = (byte)(b < 0 ? 0 : b > 255 ? 255 : b);
        }

        void ReadBlocks(byte[] d, int p, int end, Books books, int mode, int x1, int y1, int x2, int y2)
        {
            uint bits = 0;
            int left = 0;
            byte[] v4 = books.Rgb[0], v1 = books.Rgb[1];
            for (int y = y1; y < y2; y += 4)
                for (int x = x1; x < x2; x += 4)
                {
                    bool four = false;
                    if (mode != 2)
                    {
                        for (int k = mode == 1 ? 0 : 1; k < 2; k++)
                        {
                            if (left == 0)
                            {
                                if (p + 4 > end) return;
                                bits = U32(d, p); p += 4; left = 32;
                            }
                            four = (bits & 0x80000000u) != 0;
                            bits <<= 1; left--;
                            if (k == 0 && !four) goto next;
                        }
                    }
                    if (p + (four ? 4 : 1) > end) return;
                    int block = y / 4 * (Width / 4) + x / 4;
                    Kinds[block] = (byte)(four ? 4 : 1);
                    if (four)
                    {
                        for (int k = 0; k < 4; k++)
                        {
                            int o = ((y + (k & 2)) * Width + x + (k & 1) * 2) * 3, e = d[p + k] * 12;
                            Buffer.BlockCopy(books.Sent[0], d[p + k] * 6, Entries, block * 24 + k * 6, 6);
                            for (int c = 0; c < 6; c++) { Rgb[o + c] = v4[e + c]; Rgb[o + Width * 3 + c] = v4[e + 6 + c]; }
                        }
                        p += 4;
                    }
                    else
                    {
                        Buffer.BlockCopy(books.Sent[1], d[p] * 6, Entries, block * 24, 6);
                        int e = d[p++] * 12;
                        for (int k = 0; k < 4; k++)
                        {
                            int o = ((y + (k & 2)) * Width + x + (k & 1) * 2) * 3;
                            for (int c = 0; c < 6; c++) Rgb[o + c] = Rgb[o + Width * 3 + c] = v1[e + k * 3 + c % 3];
                        }
                    }
                next: ;
                }
        }
    }
}
