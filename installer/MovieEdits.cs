/*
 * MovieEdits.cs - replaces the Japanese and Chinese lettering in the movies with English while MovieConvert.cs rewrites them.
 * Part of an unofficial fan translation. C# 5, .NET Framework 4.
 *
 * The edits (translation/movies.dat, made by tools/game/movies.py) hold only our own drawings, masks and numbers. What was
 * behind the erased lettering is worked out here from the player's own movie: taken from other frames of it, or filled in
 * from the surroundings.
 *
 * Format, gzip-compressed, little-endian:
 *   "BMV3", u16 movies; per movie: u8 length + ASCII file name, u16 width, u16 height, u16 frames,
 *   u16 drawings  (u16 w, u16 h, w*h RGBA)
 *   u16 masks     (u16 w, u16 h, w*h bytes 0..255)
 *   u16 pictures  (u16 frame it starts from, list of edits): composed once, then used by the frames
 *   u16 frames    (u16 frame, list of edits)
 * A list of edits is u16 count, then u8 kind and:
 *   1 draw   u16 drawing, i16 x, y, u8 alpha, u8 mode, u8 r, g, b
 *            mode 0: over the picture; mode 1: only the difference to the colour r, g, b is added (for pictures that are
 *            fading or shining through each other)
 *   2 fill   u16 mask, i16 x, y, u8 mode, u16 source, f32 sx, tx, sy, ty
 *            the pixels with mask >= 128 are replaced: smoothly from the pixels around them and, with a source (not 65535),
 *            by the source's picture, fitted to the surroundings. Source position = sx * x + tx, sy * y + ty.
 *            mode bit 0: the source's brightness is fitted first; bit 1: the source is copied as it is
 *   3 mix    u16 mask, i16 x, y, u8 count, (u16 source, f32 weight) each    picture = sum of source * weight under the mask
 *   4 cells  u16 mask, i16 x, y, u16 source, u16 count, (u8 x / 4, u8 y / 4, i8 dx, dy) each
 *            4x4 pixels, as far as the mask reaches, come from the source at x + dx, y + dy
 *   5 level  u16 mask, i16 x, y, u16 source, i16 dx, dy, 3 f32 gain, 3 f32 add
 *            picture = source at x + dx, y + dy * gain + add under the mask
 *   6 figure u16 mask, i16 x, y, u16 source, u16 background, i16 dx, dy, u8 level, f32 gain
 *            where the source, moved by dx, dy, differs from the background (a figure that stood elsewhere), copy it * gain
 * A source is a frame number of the original movie, 32768 + the number of a composed picture, or 65534: the picture itself
 * as it was before this list of edits.
 */
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;

namespace EnglishSetup.Video
{
    public sealed class MovieEdit
    {
        public string Name;
        public int Width, Height, Frames;

        const int None = 65535, Self = 65534, Composed = 32768;

        sealed class Drawing { public int W, H; public byte[] Data; }
        sealed class Op
        {
            public int Kind, X, Y, Alpha, Mode, A = None, B = None, Dx, Dy, Level;
            public Drawing Pic;
            public float Sx, Tx, Sy, Ty;
            public float[] Gain, Add, Weights;
            public int[] Rgb, Sources;
            public byte[] Cells;
        }

        readonly Dictionary<int, List<Op>> ops = new Dictionary<int, List<Op>>();
        readonly List<KeyValuePair<int, List<Op>>> pictures = new List<KeyValuePair<int, List<Op>>>();
        readonly List<byte[]> composed = new List<byte[]>();
        readonly Dictionary<int, byte[]> needed = new Dictionary<int, byte[]>();   // frame -> RGB, null until decoded

        /// <summary>All movies of an edit file, by upper-case file name.</summary>
        public static Dictionary<string, MovieEdit> Load(Stream gz)
        {
            Dictionary<string, MovieEdit> all = new Dictionary<string, MovieEdit>();
            using (GZipStream z = new GZipStream(gz, CompressionMode.Decompress))
            using (BinaryReader r = new BinaryReader(z))
            {
                if (Encoding.ASCII.GetString(r.ReadBytes(4)) != "BMV3") throw new InvalidDataException("not a movie edit file");
                int movies = r.ReadUInt16();
                for (int i = 0; i < movies; i++)
                {
                    MovieEdit m = new MovieEdit();
                    m.Name = Encoding.ASCII.GetString(r.ReadBytes(r.ReadByte()));
                    m.Width = r.ReadUInt16(); m.Height = r.ReadUInt16(); m.Frames = r.ReadUInt16();
                    m.ReadBody(r);
                    all[m.Name.ToUpperInvariant()] = m;
                }
            }
            return all;
        }

        static Drawing[] ReadDrawings(BinaryReader r, int size)
        {
            Drawing[] all = new Drawing[r.ReadUInt16()];
            for (int i = 0; i < all.Length; i++)
            {
                Drawing b = new Drawing { W = r.ReadUInt16(), H = r.ReadUInt16() };
                b.Data = r.ReadBytes(b.W * b.H * size);
                if (b.Data.Length != b.W * b.H * size) throw new InvalidDataException("the movie edit file is cut short");
                all[i] = b;
            }
            return all;
        }

        void ReadBody(BinaryReader r)
        {
            Drawing[] draws = ReadDrawings(r, 4), masks = ReadDrawings(r, 1);
            for (int n = r.ReadUInt16(); n > 0; n--)
            {
                int start = Need(r.ReadUInt16());
                pictures.Add(new KeyValuePair<int, List<Op>>(start, ReadOps(r, draws, masks)));
            }
            for (int n = r.ReadUInt16(); n > 0; n--)
            {
                int frame = r.ReadUInt16();
                ops[frame] = ReadOps(r, draws, masks);
            }
        }

        int Need(int source)
        {
            if (source < Composed)
            {
                if (source >= Frames) throw new InvalidDataException("bad source in the movie edit file");
                needed[source] = null;
            }
            else if (source < Self && source - Composed >= pictures.Count) throw new InvalidDataException("bad picture in the movie edit file");
            return source;
        }

        List<Op> ReadOps(BinaryReader r, Drawing[] draws, Drawing[] masks)
        {
            List<Op> list = new List<Op>();
            for (int n = r.ReadUInt16(); n > 0; n--)
            {
                Op o = new Op { Kind = r.ReadByte() };
                o.Pic = (o.Kind == 1 ? draws : masks)[r.ReadUInt16()]; o.X = r.ReadInt16(); o.Y = r.ReadInt16();
                switch (o.Kind)
                {
                    case 1:
                        o.Alpha = r.ReadByte(); o.Mode = r.ReadByte();
                        o.Rgb = new int[] { r.ReadByte(), r.ReadByte(), r.ReadByte() };
                        break;
                    case 2:
                        o.Mode = r.ReadByte(); o.A = Need(r.ReadUInt16());
                        o.Sx = r.ReadSingle(); o.Tx = r.ReadSingle(); o.Sy = r.ReadSingle(); o.Ty = r.ReadSingle();
                        break;
                    case 3:
                        o.Sources = new int[r.ReadByte()];
                        o.Weights = new float[o.Sources.Length];
                        for (int i = 0; i < o.Sources.Length; i++) { o.Sources[i] = Need(r.ReadUInt16()); o.Weights[i] = r.ReadSingle(); }
                        break;
                    case 4: o.A = Need(r.ReadUInt16()); o.Cells = r.ReadBytes(r.ReadUInt16() * 4); break;
                    case 5:
                        o.A = Need(r.ReadUInt16()); o.Dx = r.ReadInt16(); o.Dy = r.ReadInt16();
                        o.Gain = new float[] { r.ReadSingle(), r.ReadSingle(), r.ReadSingle() };
                        o.Add = new float[] { r.ReadSingle(), r.ReadSingle(), r.ReadSingle() };
                        break;
                    case 6:
                        o.A = Need(r.ReadUInt16()); o.B = Need(r.ReadUInt16()); o.Dx = r.ReadInt16(); o.Dy = r.ReadInt16();
                        o.Level = Math.Max(1, (int)r.ReadByte());
                        o.Gain = new float[] { r.ReadSingle() };
                        break;
                    default: throw new InvalidDataException("unknown movie edit " + o.Kind);
                }
                list.Add(o);
            }
            return list;
        }

        // ------------------------------------------------------------ use
        public bool NeedsSource(int frame) { return needed.ContainsKey(frame); }
        public void SetSource(int frame, byte[] rgb) { needed[frame] = (byte[])rgb.Clone(); }
        public bool Changes(int frame) { return ops.ContainsKey(frame); }

        /// <summary>After all SetSource calls and before the first Apply.</summary>
        public void Prepare()
        {
            composed.Clear();
            foreach (KeyValuePair<int, List<Op>> p in pictures)
            {
                byte[] rgb = (byte[])Picture(p.Key, null).Clone();
                Carry(p.Value, rgb);
                composed.Add(rgb);
            }
        }

        /// <summary>Apply this frame's edits to rgb (top-down RGB24, changed in place). Safe to call from several threads.</summary>
        public void Apply(int frame, byte[] rgb)
        {
            List<Op> l;
            if (ops.TryGetValue(frame, out l)) Carry(l, rgb);
        }

        byte[] Picture(int s, byte[] self)
        {
            if (s == None) return null;
            if (s == Self) return self;
            byte[] p = s >= Composed ? composed[s - Composed] : needed[s];
            if (p == null) throw new InvalidDataException("a frame needed for the movie's edits is missing");
            return p;
        }

        void Carry(List<Op> list, byte[] rgb)
        {
            byte[] self = null;
            foreach (Op o in list) if (o.A == Self || o.B == Self || (o.Sources != null && Array.IndexOf(o.Sources, Self) >= 0)) { self = (byte[])rgb.Clone(); break; }
            foreach (Op o in list)
            {
                byte[] a = Picture(o.A, self), b = Picture(o.B, self);
                if (o.Kind == 1) Draw(o, rgb);
                else if (o.Kind == 2) Fill(o, rgb, a);
                else if (o.Kind == 3) Mix(o, rgb, self);
                else if (o.Kind == 4) CopyCells(o, rgb, a);
                else Masked(o, rgb, a, b);
            }
        }

        static byte Clip(float v) { int i = (int)Math.Floor(v + 0.5f); return (byte)(i < 0 ? 0 : i > 255 ? 255 : i); }

        void Draw(Op o, byte[] rgb)
        {
            for (int y = Math.Max(0, -o.Y); y < o.Pic.H && y + o.Y < Height; y++)
                for (int x = Math.Max(0, -o.X); x < o.Pic.W && x + o.X < Width; x++)
                {
                    int s = (y * o.Pic.W + x) * 4, d = ((y + o.Y) * Width + x + o.X) * 3, a = o.Pic.Data[s + 3] * o.Alpha;
                    if (a == 0) continue;
                    for (int c = 0; c < 3; c++)
                        rgb[d + c] = Clip(rgb[d + c] + a * (o.Pic.Data[s + c] - (o.Mode == 1 ? o.Rgb[c] : rgb[d + c])) / 65025f);
                }
        }

        void Mix(Op o, byte[] rgb, byte[] self)
        {
            byte[][] from = Array.ConvertAll(o.Sources, i => Picture(i, self));
            for (int y = Math.Max(0, -o.Y); y < o.Pic.H && y + o.Y < Height; y++)
                for (int x = Math.Max(0, -o.X); x < o.Pic.W && x + o.X < Width; x++)
                {
                    int m = o.Pic.Data[y * o.Pic.W + x], d = ((y + o.Y) * Width + x + o.X) * 3;
                    if (m == 0) continue;
                    for (int c = d; c < d + 3; c++)
                    {
                        float v = 0;
                        for (int i = 0; i < from.Length; i++) v += from[i][c] * o.Weights[i];
                        rgb[c] = Clip(rgb[c] + (v - rgb[c]) * m / 255f);
                    }
                }
        }

        void CopyCells(Op o, byte[] rgb, byte[] a)
        {
            for (int i = 0; i + 4 <= o.Cells.Length; i += 4)
                for (int k = 0; k < 16; k++)
                {
                    int px = o.Cells[i] * 4 + k % 4, py = o.Cells[i + 1] * 4 + k / 4, x = px - o.X, y = py - o.Y;
                    if (x < 0 || y < 0 || x >= o.Pic.W || y >= o.Pic.H || o.Pic.Data[y * o.Pic.W + x] < 128) continue;
                    int sx = px + (sbyte)o.Cells[i + 2], sy = py + (sbyte)o.Cells[i + 3];
                    if (sx < 0 || sy < 0 || sx >= Width || sy >= Height || px >= Width || py >= Height) continue;
                    Buffer.BlockCopy(a, (sy * Width + sx) * 3, rgb, (py * Width + px) * 3, 3);
                }
        }

        /// <summary>Level and figure: one source, moved.</summary>
        void Masked(Op o, byte[] rgb, byte[] a, byte[] b)
        {
            for (int y = Math.Max(0, -o.Y); y < o.Pic.H && y + o.Y < Height; y++)
                for (int x = Math.Max(0, -o.X); x < o.Pic.W && x + o.X < Width; x++)
                {
                    int m = o.Pic.Data[y * o.Pic.W + x], px = x + o.X, py = y + o.Y, d = (py * Width + px) * 3;
                    int sx = o.Kind == 5 ? px + o.Dx : px - o.Dx, sy = o.Kind == 5 ? py + o.Dy : py - o.Dy, s = (sy * Width + sx) * 3;
                    if (m == 0 || sx < 0 || sy < 0 || sx >= Width || sy >= Height) continue;
                    if (o.Kind == 5)
                    {
                        for (int c = 0; c < 3; c++) rgb[d + c] = Clip(rgb[d + c] + (a[s + c] * o.Gain[c] + o.Add[c] - rgb[d + c]) * m / 255f);
                        continue;
                    }
                    int diff = 0;
                    for (int c = 0; c < 3; c++) diff = Math.Max(diff, Math.Abs(a[s + c] - b[s + c]));
                    float k = Math.Max(0f, Math.Min(1f, diff / (float)o.Level - 1f)) * m / 255f;    // a soft edge between "level" and twice that
                    for (int c = 0; c < 3; c++) rgb[d + c] = Clip(rgb[d + c] + k * (a[s + c] * o.Gain[0] - rgb[d + c]));
                }
        }

        // ------------------------------------------------------------ fill
        const int Ring = 6;

        void Fill(Op o, byte[] rgb, byte[] src)
        {
            // the box around the mask, with some of its surroundings
            int bx0 = o.Pic.W, by0 = o.Pic.H, bx1 = -1, by1 = -1;
            for (int y = 0; y < o.Pic.H; y++)
                for (int x = 0; x < o.Pic.W; x++)
                    if (o.Pic.Data[y * o.Pic.W + x] >= 128)
                    { bx0 = Math.Min(bx0, x); bx1 = Math.Max(bx1, x); by0 = Math.Min(by0, y); by1 = Math.Max(by1, y); }
            if (bx1 < 0) return;
            int x0 = Math.Max(0, bx0 + o.X - Ring), y0 = Math.Max(0, by0 + o.Y - Ring);
            int x1 = Math.Min(Width, bx1 + o.X + Ring + 1), y1 = Math.Min(Height, by1 + o.Y + Ring + 1), w = x1 - x0, h = y1 - y0;
            if (w <= 0 || h <= 0) return;
            bool[] hole = new bool[w * h];
            for (int y = by0; y <= by1; y++)
                for (int x = bx0; x <= bx1; x++)
                {
                    int px = x + o.X - x0, py = y + o.Y - y0;
                    if (o.Pic.Data[y * o.Pic.W + x] >= 128 && px >= 0 && py >= 0 && px < w && py < h) hole[py * w + px] = true;
                }
            float[] under = new float[w * h * 3], diff = new float[w * h * 3];
            if (src != null)
                for (int y = 0; y < h; y++)
                    for (int x = 0; x < w; x++) Sample(src, o.Sx * (x + x0) + o.Tx, o.Sy * (y + y0) + o.Ty, under, (y * w + x) * 3);
            if ((o.Mode & 1) != 0)
                for (int c = 0; c < 3; c++)
                {
                    double pp = 1, pq = 1;
                    for (int i = 0; i < w * h; i++)
                        if (!hole[i])
                        {
                            float p = under[i * 3 + c], q = rgb[((i / w + y0) * Width + i % w + x0) * 3 + c];
                            pp += p * p; pq += p * q;
                        }
                    float g = (float)Math.Min(2, pq / pp);
                    for (int i = c; i < under.Length; i += 3) under[i] *= g;
                }
            if ((o.Mode & 2) == 0)
            {
                float[] weight = new float[w * h];
                for (int i = 0; i < w * h; i++)
                {
                    if (hole[i]) continue;
                    weight[i] = 1;
                    int d = ((i / w + y0) * Width + i % w + x0) * 3;
                    for (int c = 0; c < 3; c++) diff[i * 3 + c] = rgb[d + c] - under[i * 3 + c];
                }
                Smooth(diff, weight, hole, w, h);
            }
            for (int i = 0; i < w * h; i++)
                if (hole[i])
                {
                    int d = ((i / w + y0) * Width + i % w + x0) * 3;
                    for (int c = 0; c < 3; c++) rgb[d + c] = Clip(under[i * 3 + c] + diff[i * 3 + c]);
                }
        }

        void Sample(byte[] src, float x, float y, float[] to, int o)
        {
            x = Math.Max(0, Math.Min(Width - 1.001f, x)); y = Math.Max(0, Math.Min(Height - 1.001f, y));
            int ix = (int)x, iy = (int)y, s = (iy * Width + ix) * 3, down = Width * 3;
            float fx = x - ix, fy = y - iy;
            for (int c = 0; c < 3; c++)
                to[o + c] = (src[s + c] * (1 - fx) + src[s + 3 + c] * fx) * (1 - fy) + (src[s + down + c] * (1 - fx) + src[s + down + 3 + c] * fx) * fy;
        }

        /// <summary>Continue v (three values a pixel) smoothly into the hole: averages of ever larger squares, then relaxation.</summary>
        static void Smooth(float[] v, float[] weight, bool[] hole, int w, int h)
        {
            if (Array.IndexOf(hole, true) < 0) return;
            if (w > 1 || h > 1)
            {
                int w2 = (w + 1) / 2, h2 = (h + 1) / 2;
                float[] v2 = new float[w2 * h2 * 3], k2 = new float[w2 * h2];
                for (int y = 0; y < h; y++)
                    for (int x = 0; x < w; x++)
                    {
                        int i = y * w + x, j = (y / 2) * w2 + x / 2;
                        float k = weight[i];
                        if (k <= 0) continue;
                        k2[j] += k;
                        for (int c = 0; c < 3; c++) v2[j * 3 + c] += v[i * 3 + c] * k;
                    }
                bool[] hole2 = new bool[w2 * h2];
                for (int j = 0; j < k2.Length; j++)
                {
                    if (k2[j] > 0) { for (int c = 0; c < 3; c++) v2[j * 3 + c] /= k2[j]; k2[j] = Math.Min(1, k2[j]); }
                    else hole2[j] = true;
                }
                Smooth(v2, k2, hole2, w2, h2);
                for (int y = 0; y < h; y++)
                    for (int x = 0; x < w; x++)
                    {
                        if (!hole[y * w + x]) continue;
                        int ax = x / 2, ay = y / 2;
                        int qx = Math.Max(0, Math.Min(w2 - 1, ax + ((x & 1) == 0 ? -1 : 1))), qy = Math.Max(0, Math.Min(h2 - 1, ay + ((y & 1) == 0 ? -1 : 1)));
                        for (int c = 0; c < 3; c++)
                            v[(y * w + x) * 3 + c] = 0.5625f * v2[(ay * w2 + ax) * 3 + c] + 0.0625f * v2[(qy * w2 + qx) * 3 + c]
                                                     + 0.1875f * (v2[(ay * w2 + qx) * 3 + c] + v2[(qy * w2 + ax) * 3 + c]);
                    }
            }
            for (int round = 0; round < 12; round++)
                for (int y = 0; y < h; y++)
                    for (int x = 0; x < w; x++)
                    {
                        int i = y * w + x;
                        if (!hole[i]) continue;
                        int l = x > 0 ? i - 1 : i, r = x < w - 1 ? i + 1 : i, u = y > 0 ? i - w : i, d = y < h - 1 ? i + w : i;
                        for (int c = 0; c < 3; c++) v[i * 3 + c] = 0.25f * (v[l * 3 + c] + v[r * 3 + c] + v[u * 3 + c] + v[d * 3 + c]);
                    }
        }
    }
}
