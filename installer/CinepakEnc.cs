/*
 * CinepakEnc.cs - writes changed frames of a Cinepak movie. The format is described in Cinepak.cs.
 * Part of an unofficial fan translation. Original code; C# 5, .NET Framework 4, no dependencies.
 *
 * Blocks that were not changed are sent with the codebook entries of the original, so they come out as they were; only
 * changed blocks are coded anew. The picture is divided into at most three strips, because Windows' own decoder
 * refuses more. Frames without any change keep the original data where the decoder's state allows it.
 *
 * Distances: with m = Y + V/3 + U/2 (the mean of R, G, B), the squared RGB error of an entry's four pixels is exactly
 *   3 * sum(dm^2) + 14 * dU^2 + 56/3 * dV^2, so entries are compared as points (sqrt 3 * m[4], sqrt 14 * U, sqrt 56/3 * V).
 */
using System;
using System.Collections.Generic;
using System.IO;
using System.Threading.Tasks;

namespace EnglishSetup.Video
{
    public sealed class CinepakEncoder
    {
        /// <summary>Squared error that is worth one byte.</summary>
        const double Lambda = 24;
        /// <summary>A block is left as it is while its wanted pixels differ by no more than this from when it was sent.</summary>
        const int Still = 2;
        /// <summary>Entries are not told apart for less squared error than this (over all blocks that use them).</summary>
        const double Settled = 40;
        const int KeyInterval = 30, MostStrips = 3;
        // Windows' own decoder (iccvid.dll) spoils a V1 entry whenever it gets less than a whole V1 codebook: number 193, or the
        // one after the last entry sent. So our V1 codebooks are always sent whole, and 193 is never used.
        const int BadV1 = 193;

        public static readonly ParallelOptions Threads = new ParallelOptions { MaxDegreeOfParallelism = Math.Max(1, Math.Min(8, Environment.ProcessorCount - 1)) };

        readonly int w, h, bw, bh;
        readonly CinepakDecoder shown;            // what the player sees: decodes our own output
        readonly byte[] sentFor;                  // the wanted pixels when a block was last sent
        bool same;                                // the player's decoder is in the state the original data expects
        int sinceKey = int.MaxValue / 2;

        public CinepakEncoder(int width, int height)
        {
            w = width; h = height; bw = w / 4; bh = h / 4;
            shown = new CinepakDecoder(w, h);
            sentFor = new byte[w * h * 3];
        }

        /// <summary>The picture after the last frame, as the player shows it.</summary>
        public byte[] Shown { get { return shown.Rgb; } }

        /// <summary>True if a frame can be decoded without the frames before it.</summary>
        public static bool IsKey(byte[] d)
        {
            if (d.Length < 22 || (d[0] & 1) != 0) return false;
            int n = CinepakDecoder.U16(d, 8), p = 10;
            for (int s = 0; s < n && p + 12 <= d.Length; s++)
            {
                int end = Math.Min(d.Length, p + CinepakDecoder.U16(d, p + 2));
                bool all = false;
                for (int q = p + 12; q + 4 <= end; q += Math.Max(4, CinepakDecoder.U16(d, q + 2)))
                    all |= d[q] == 0x30 || d[q] == 0x32;
                if (!all) return false;
                p = end;
            }
            return true;
        }

        /// <summary>
        /// One frame: its original data, the original picture with its blocks (see CinepakDecoder.Kinds), and the wanted
        /// picture (the same array as the original picture if nothing is changed).
        /// </summary>
        public byte[] Encode(byte[] original, byte[] picture, byte[] kinds, byte[] entries, byte[] wanted, out bool key)
        {
            bool originalKey = IsKey(original);
            if (ReferenceEquals(picture, wanted) && (same || originalKey) && original.Length >= 10)
            {
                key = originalKey;
                same = true;
                sinceKey = key ? 0 : sinceKey + 1;
                shown.Decode(original);
                Buffer.BlockCopy(picture, 0, sentFor, 0, sentFor.Length);
                return original;
            }
            same = false;
            // what to do with each block: 0 leave, 1/4 send the original's entries, 2/5 send ours again, 9 code anew
            byte[] todo = new byte[bw * bh];
            int fresh = 0;
            bool first = sinceKey >= KeyInterval;
            for (int b = 0; b < todo.Length; b++)
            {
                bool kept, sameAsSent, sameAsShown;
                Compare(b, picture, wanted, out kept, out sameAsSent, out sameAsShown);
                if (sameAsShown || (sameAsSent && !kept)) todo[b] = (byte)(kept && kinds[b] != 0 ? kinds[b] : shown.Kinds[b] + 1);
                else { todo[b] = kept && kinds[b] != 0 ? kinds[b] : (byte)9; fresh++; }
                if (sameAsShown || (sameAsSent && !kept)) todo[b] |= 0x80;      // may be skipped
                if ((todo[b] & 0x7F) == 1 && shown.Kinds[b] == 0 && !kept) todo[b] = 9;
            }
            key = first || fresh > todo.Length * 9 / 10;
            if (!key) for (int b = 0; b < todo.Length; b++) if (todo[b] >= 0x80) todo[b] = 0;
            if (key) for (int b = 0; b < todo.Length; b++) todo[b] &= 0x7F;

            List<int> cuts = Divide(todo, entries, wanted);
            int strips = cuts.Count - 1;
            Strip[] all = new Strip[strips];
            for (int s = 0; s < strips; s++) all[s] = new Strip { Y0 = cuts[s], Y1 = cuts[s + 1] };
            Parallel.For(0, strips, Threads, s => Choose(all[s], todo, entries, wanted));

            MemoryStream ms = new MemoryStream();
            ms.Write(new byte[10], 0, 10);
            CinepakDecoder.Books before = new CinepakDecoder.Books();
            for (int s = 0; s < strips; s++)
            {
                CinepakDecoder.Books b = new CinepakDecoder.Books();
                if (key) b.CopyFrom(before);
                else if (shown.Strips[s] != null) b.CopyFrom(shown.Strips[s]);
                WriteStrip(ms, all[s], todo, b, key, s == 0);
                before = b;
            }
            byte[] d = ms.ToArray();
            d[0] = (byte)(key ? 0 : 1);
            d[1] = (byte)(d.Length >> 16); d[2] = (byte)(d.Length >> 8); d[3] = (byte)d.Length;
            Put16(d, 4, w); Put16(d, 6, h); Put16(d, 8, strips);
            shown.Decode(d);
            for (int b = 0; b < todo.Length; b++)
                if (todo[b] == 9 || todo[b] == 1 || todo[b] == 4)
                    for (int y = 0; y < 4; y++)
                    {
                        int o = ((b / bw * 4 + y) * w + b % bw * 4) * 3;
                        Buffer.BlockCopy(wanted, o, sentFor, o, 12);
                    }
            sinceKey = key ? 0 : sinceKey + 1;
            return d;
        }

        static void Put16(byte[] d, int p, int v) { d[p] = (byte)(v >> 8); d[p + 1] = (byte)v; }

        void Compare(int b, byte[] picture, byte[] wanted, out bool kept, out bool sameAsSent, out bool sameAsShown)
        {
            kept = sameAsSent = sameAsShown = true;
            for (int y = 0; y < 4; y++)
            {
                int o = ((b / bw * 4 + y) * w + b % bw * 4) * 3;
                for (int i = o; i < o + 12; i++)
                {
                    int v = wanted[i], e = v - sentFor[i];
                    if (v != picture[i]) kept = false;
                    if (e > Still || e < -Still) sameAsSent = false;
                    if (v != shown.Rgb[i]) sameAsShown = false;
                }
            }
        }

        // ------------------------------------------------------------ strips
        sealed class Strip
        {
            public int Y0, Y1;                                       // rows of blocks
            public byte[][] Book = new byte[2][];                    // the entries chosen, 6 bytes each (0 = V4, 1 = V1)
            public byte[] Mode, Index;                               // per block: 0, 1, 4; four indices
        }

        static long Key6(byte[] e, int p)
        {
            return e[p] | (long)e[p + 1] << 8 | (long)e[p + 2] << 16 | (long)e[p + 3] << 24 | (long)e[p + 4] << 32 | (long)e[p + 5] << 40;
        }

        /// <summary>Cut the picture into strips so that each needs no more entries than a codebook holds, as far as possible.</summary>
        List<int> Divide(byte[] todo, byte[] entries, byte[] wanted)
        {
            for (double most = 250; ; most *= 1.25)
            {
                List<int> cuts = new List<int> { 0 };
                HashSet<long> v4 = new HashSet<long>(), v1 = new HashSet<long>();
                double fresh = 0;
                int bytes = 0;
                for (int y = 0; y < bh; y++)
                {
                    int rowFresh = 0, rowBytes = 0;
                    HashSet<long> n4 = new HashSet<long>(), n1 = new HashSet<long>();
                    for (int b = y * bw; b < (y + 1) * bw; b++)
                    {
                        int t = todo[b];
                        if (t == 0) continue;
                        rowBytes += 4;
                        if (t == 9) { rowFresh++; continue; }
                        byte[] e = t == 1 || t == 4 ? entries : shown.Entries;
                        if (t == 1 || t == 2) n1.Add(Key6(e, b * 24));
                        else for (int k = 0; k < 4; k++) n4.Add(Key6(e, b * 24 + k * 6));
                    }
                    n4.ExceptWith(v4); n1.ExceptWith(v1);
                    // a block coded anew needs about one new entry
                    bool full = v4.Count + n4.Count + (fresh + rowFresh) * 0.7 > most || v1.Count + n1.Count + (fresh + rowFresh) * 0.4 > most
                                || bytes + rowBytes > 40000;
                    if (full && y > cuts[cuts.Count - 1])
                    {
                        cuts.Add(y);
                        v4.Clear(); v1.Clear(); fresh = 0; bytes = 0;
                        for (int b = y * bw; b < (y + 1) * bw; b++)
                        {
                            int t = todo[b];
                            if (t == 0 || t == 9) continue;
                            byte[] e = t == 1 || t == 4 ? entries : shown.Entries;
                            if (t == 1 || t == 2) v1.Add(Key6(e, b * 24));
                            else for (int k = 0; k < 4; k++) v4.Add(Key6(e, b * 24 + k * 6));
                        }
                    }
                    else { v4.UnionWith(n4); v1.UnionWith(n1); }
                    fresh += rowFresh; bytes += rowBytes;
                }
                cuts.Add(bh);
                if (cuts.Count - 1 <= MostStrips) return cuts;
            }
        }

        // ------------------------------------------------------------ choosing the entries
        static readonly float RootM = (float)Math.Sqrt(3), RootU = (float)Math.Sqrt(14), RootV = (float)Math.Sqrt(56 / 3.0);

        sealed class Points
        {
            public readonly List<float> P = new List<float>();       // 6 per point
            public readonly List<float> Weight = new List<float>();
            public readonly List<long> Raw = new List<long>();       // the entry as the original has it, or -1
            readonly Dictionary<long, int> known = new Dictionary<long, int>();

            public int AddEntry(byte[] e, int p)
            {
                long k = Key6(e, p);
                int i;
                if (known.TryGetValue(k, out i)) { Weight[i]++; return i; }
                known[k] = i = Weight.Count;
                float u = (sbyte)e[p + 4], v = (sbyte)e[p + 5];
                for (int c = 0; c < 4; c++) P.Add(RootM * (e[p + c] + v / 3 + u / 2));
                P.Add(RootU * u); P.Add(RootV * v);
                Weight.Add(1); Raw.Add(k);
                return i;
            }

            public int Add(float[] m, float u, float v)
            {
                for (int c = 0; c < 4; c++) P.Add(RootM * m[c]);
                P.Add(RootU * u); P.Add(RootV * v);
                Weight.Add(1); Raw.Add(-1);
                return Weight.Count - 1;
            }
        }

        /// <summary>The best entry for four areas of "size" x "size" pixels; returns the error that stays even so.</summary>
        double Fit(byte[] rgb, int x, int y, int size, float[] m, out float u, out float v)
        {
            double su = 0, sv = 0, sum2 = 0;
            for (int k = 0; k < 4; k++)
            {
                int r = 0, g = 0, b = 0;
                for (int j = 0; j < size; j++)
                    for (int i = 0; i < size; i++)
                    {
                        int o = ((y + (k >> 1) * size + j) * w + x + (k & 1) * size + i) * 3;
                        r += rgb[o]; g += rgb[o + 1]; b += rgb[o + 2];
                        sum2 += rgb[o] * rgb[o] + rgb[o + 1] * rgb[o + 1] + rgb[o + 2] * rgb[o + 2];
                    }
                m[k] = (r + g + b) / (3f * size * size);
                su += -r - 2 * g + 3 * b; sv += 5 * r - 4 * g - b;
            }
            int n = size * size;
            u = (float)(su / (7 * 4 * n)); v = (float)(sv / (14 * 4 * n));
            double have = 14 * u * u + 56 / 3.0 * v * v;
            for (int k = 0; k < 4; k++) have += 3 * m[k] * m[k];
            return Math.Max(0, sum2 - n * have);
        }

        void Choose(Strip s, byte[] todo, byte[] entries, byte[] wanted)
        {
            int n = (s.Y1 - s.Y0) * bw, start = s.Y0 * bw;
            s.Mode = new byte[n]; s.Index = new byte[n * 4];
            Points p4 = new Points(), p1 = new Points();
            int[] at4 = new int[n * 4], at1 = new int[n];
            float[] m = new float[4];
            float u, v;
            float[] lost = new float[n];
            for (int i = 0; i < n; i++)
            {
                int b = start + i, t = todo[b];
                at1[i] = at4[i * 4] = -1;
                if (t == 0) continue;
                if (t != 9)
                {
                    byte[] e = t == 1 || t == 4 ? entries : shown.Entries;
                    s.Mode[i] = (byte)(t <= 2 ? 1 : 4);
                    if (t <= 2) at1[i] = p1.AddEntry(e, b * 24);
                    else for (int k = 0; k < 4; k++) at4[i * 4 + k] = p4.AddEntry(e, b * 24 + k * 6);
                    continue;
                }
                int x = b % bw * 4, y = b / bw * 4;
                double e1 = Fit(wanted, x, y, 2, m, out u, out v);
                lost[i] = (float)e1;
                if (e1 < 48 * 60) at1[i] = p1.Add(m, u, v);                           // otherwise V1 will not be chosen
                if (e1 > 3 * Lambda)
                    for (int k = 0; k < 4; k++)
                    {
                        Fit(wanted, x + (k & 1) * 2, y + (k >> 1) * 2, 1, m, out u, out v);
                        at4[i * 4 + k] = p4.Add(m, u, v);
                    }
            }
            int[] to4, to1;
            float[] off4, off1;
            s.Book[0] = Cluster(p4, 256, out to4, out off4);
            s.Book[1] = Cluster(p1, 255, out to1, out off1);
            for (int i = 0; i < n; i++)
            {
                if (todo[start + i] == 0) continue;
                if (s.Mode[i] == 0)
                {
                    double e1 = at1[i] < 0 ? double.MaxValue : lost[i] + 4 * off1[at1[i]], e4 = double.MaxValue;
                    if (at4[i * 4] >= 0) { e4 = 3 * Lambda; for (int k = 0; k < 4; k++) e4 += off4[at4[i * 4 + k]]; }
                    s.Mode[i] = (byte)(e1 <= e4 ? 1 : 4);
                }
                if (s.Mode[i] == 1) s.Index[i * 4] = (byte)to1[at1[i]];
                else for (int k = 0; k < 4; k++) s.Index[i * 4 + k] = (byte)to4[at4[i * 4 + k]];
            }
        }

        static float Distance(float[] a, int i, float[] b, int j)
        {
            float s = 0;
            for (int c = 0; c < 6; c++) { float d = a[i * 6 + c] - b[j * 6 + c]; s += d * d; }
            return s;
        }

        /// <summary>At most "most" entries for the points; to: the entry of each point, off: its squared distance.</summary>
        static byte[] Cluster(Points points, int most, out int[] to, out float[] off)
        {
            int n = points.Weight.Count;
            float[] p = points.P.ToArray(), weight = points.Weight.ToArray();
            to = new int[n]; off = new float[n];
            if (n == 0) return new byte[0];
            // split the worst group in two until there are enough
            List<int[]> groups = new List<int[]>();
            List<double> cost = new List<double>();
            int[] every = new int[n];
            for (int i = 0; i < n; i++) every[i] = i;
            groups.Add(every); cost.Add(Spread(p, weight, every));
            while (groups.Count < most)
            {
                int worst = 0;
                for (int g = 1; g < groups.Count; g++) if (cost[g] > cost[worst]) worst = g;
                if (cost[worst] < Settled) break;
                int[] a, b;
                Split(p, weight, groups[worst], out a, out b);
                if (a.Length == 0 || b.Length == 0) { cost[worst] = 0; continue; }
                groups[worst] = a; cost[worst] = Spread(p, weight, a);
                groups.Add(b); cost.Add(Spread(p, weight, b));
            }
            int k = groups.Count;
            for (int g = 0; g < k; g++) foreach (int i in groups[g]) to[i] = g;
            float[] centre = new float[k * 6];
            bool crowded = k >= most;
            for (int round = 0; ; round++)
            {
                Centres(p, weight, to, centre, k);
                if (!crowded || round == 5) break;
                Nearest(p, centre, k, to, off);
            }
            // round to what can be sent; a group that is one entry of the original keeps it exactly
            byte[] book = new byte[k * 6];
            long[] raw = new long[k];
            for (int g = 0; g < k; g++) raw[g] = -2;
            for (int i = 0; i < n; i++) raw[to[i]] = raw[to[i]] == -2 || raw[to[i]] == points.Raw[i] ? points.Raw[i] : -1;
            for (int g = 0; g < k; g++)
            {
                if (raw[g] >= 0) { for (int c = 0; c < 6; c++) book[g * 6 + c] = (byte)(raw[g] >> 8 * c); }
                else
                {
                    int u = Limit(centre[g * 6 + 4] / RootU, -128, 127), v = Limit(centre[g * 6 + 5] / RootV, -128, 127);
                    for (int c = 0; c < 4; c++) book[g * 6 + c] = (byte)Limit(centre[g * 6 + c] / RootM - v / 3f - u / 2f, 0, 255);
                    book[g * 6 + 4] = (byte)u; book[g * 6 + 5] = (byte)v;
                }
                float uu = (sbyte)book[g * 6 + 4], vv = (sbyte)book[g * 6 + 5];
                for (int c = 0; c < 4; c++) centre[g * 6 + c] = RootM * (book[g * 6 + c] + vv / 3 + uu / 2);
                centre[g * 6 + 4] = RootU * uu; centre[g * 6 + 5] = RootV * vv;
            }
            Nearest(p, centre, k, to, off);
            return book;
        }

        static int Limit(float v, int lo, int hi) { int i = (int)Math.Floor(v + 0.5f); return i < lo ? lo : i > hi ? hi : i; }

        static void Nearest(float[] p, float[] centre, int k, int[] to, float[] off)
        {
            for (int i = 0; i < to.Length; i++)
            {
                int best = to[i], o = i * 6;
                float least = Distance(p, i, centre, best);
                for (int g = 0, q = 0; g < k && least > 0; g++, q += 6)
                {
                    float d = p[o] - centre[q], s = d * d;
                    d = p[o + 1] - centre[q + 1]; s += d * d;
                    if (s >= least) continue;
                    d = p[o + 2] - centre[q + 2]; s += d * d;
                    d = p[o + 3] - centre[q + 3]; s += d * d;
                    if (s >= least) continue;
                    d = p[o + 4] - centre[q + 4]; s += d * d;
                    d = p[o + 5] - centre[q + 5]; s += d * d;
                    if (s < least) { least = s; best = g; }
                }
                to[i] = best; off[i] = least;
            }
        }

        static void Centres(float[] p, float[] weight, int[] to, float[] centre, int k)
        {
            float[] sum = new float[k * 6], total = new float[k];
            for (int i = 0; i < to.Length; i++)
            {
                total[to[i]] += weight[i];
                for (int c = 0; c < 6; c++) sum[to[i] * 6 + c] += weight[i] * p[i * 6 + c];
            }
            for (int g = 0; g < k; g++)
                if (total[g] > 0) for (int c = 0; c < 6; c++) centre[g * 6 + c] = sum[g * 6 + c] / total[g];
        }

        static double Spread(float[] p, float[] weight, int[] group)
        {
            double all = 0, total = 0;
            for (int c = 0; c < 6; c++)
            {
                double s = 0, s2 = 0;
                total = 0;
                foreach (int i in group) { double x = p[i * 6 + c]; s += weight[i] * x; s2 += weight[i] * x * x; total += weight[i]; }
                all += s2 - s * s / total;
            }
            return group.Length < 2 ? 0 : Math.Max(0, all);
        }

        static void Split(float[] p, float[] weight, int[] group, out int[] a, out int[] b)
        {
            int axis = 0;
            double most = -1, middle = 0;
            for (int c = 0; c < 6; c++)
            {
                double s = 0, s2 = 0, total = 0;
                foreach (int i in group) { double x = p[i * 6 + c]; s += weight[i] * x; s2 += weight[i] * x * x; total += weight[i]; }
                double d = s2 - s * s / total;
                if (d > most) { most = d; axis = c; middle = s / total; }
            }
            List<int> l = new List<int>(), r = new List<int>();
            foreach (int i in group) (p[i * 6 + axis] <= middle ? l : r).Add(i);
            a = l.ToArray(); b = r.ToArray();
        }

        // ------------------------------------------------------------ writing
        void WriteStrip(MemoryStream ms, Strip s, byte[] todo, CinepakDecoder.Books state, bool key, bool first)
        {
            long at = ms.Position;
            ms.Write(new byte[12], 0, 12);
            int[][] place = new int[2][];
            for (int k = 0; k < 2; k++) place[k] = WriteBook(ms, s.Book[k], state, k, key && first);
            WriteBlocks(ms, s, todo, place, key);
            if ((ms.Position & 1) != 0) ms.WriteByte(0);
            long end = ms.Position;
            byte[] head = new byte[12];
            Put16(head, 0, key && first ? 0x1000 : 0x1100);
            Put16(head, 2, (int)(end - at));
            if (end - at > 65535) throw new InvalidDataException("a strip of the movie became too large");
            Put16(head, 8, (s.Y1 - s.Y0) * 4); Put16(head, 10, w);
            ms.Position = at;
            ms.Write(head, 0, 12);
            ms.Position = end;
        }

        static void Chunk(MemoryStream ms, int id, MemoryStream body)
        {
            byte[] d = body.ToArray(), head = new byte[4];
            Put16(head, 0, id);
            Put16(head, 2, d.Length + 4);
            ms.Write(head, 0, 4);
            ms.Write(d, 0, d.Length);
        }

        /// <summary>Put the entries into the codebook, using those that are already there; returns where each entry is.</summary>
        static int[] WriteBook(MemoryStream ms, byte[] book, CinepakDecoder.Books state, int which, bool all)
        {
            int n = book.Length / 6;
            int[] place = new int[n];
            bool[] used = new bool[256], send = new bool[256];
            if (which == 1) used[BadV1] = true;
            Dictionary<long, int> there = new Dictionary<long, int>();
            for (int i = 255; i >= 0; i--) if (state.Known[which][i] && !used[i]) there[Key6(state.Sent[which], i * 6)] = i;
            for (int g = 0; g < n; g++)
            {
                int i;
                place[g] = there.TryGetValue(Key6(book, g * 6), out i) ? i : -1;
                if (place[g] >= 0) used[i] = true;
            }
            int next = 0, count = 0;
            for (int g = 0; g < n; g++)
            {
                if (place[g] >= 0) continue;
                while (used[next]) next++;
                place[g] = next; used[next] = send[next] = true; count++;
                Buffer.BlockCopy(book, g * 6, state.Sent[which], next * 6, 6);
                state.Known[which][next] = true;
            }
            MemoryStream body = new MemoryStream();
            if (which == 1 && n > 0)
            {
                all = true;
                for (int i = 0; i < 256; i++) state.Known[which][i] = true;
                body.Write(state.Sent[which], 0, 256 * 6);
            }
            else if (all)                                   // from entry 0 on, without gaps
                body.Write(state.Sent[which], 0, count == 0 ? 0 : (Array.LastIndexOf(send, true) + 1) * 6);
            else
                for (int i = 0; i < 256; i += 32)
                {
                    uint bits = 0;
                    for (int k = 0; k < 32; k++) if (send[i + k]) bits |= 0x80000000u >> k;
                    Put32(body, bits);
                    for (int k = 0; k < 32; k++) if (send[i + k]) body.Write(state.Sent[which], (i + k) * 6, 6);
                }
            Chunk(ms, (all ? 0x2000 : 0x2100) + which * 0x200, body);
            return place;
        }

        static void Put32(MemoryStream ms, uint v)
        {
            ms.WriteByte((byte)(v >> 24)); ms.WriteByte((byte)(v >> 16)); ms.WriteByte((byte)(v >> 8)); ms.WriteByte((byte)v);
        }

        static void WriteBlocks(MemoryStream ms, Strip s, byte[] todo, int[][] place, bool key)
        {
            MemoryStream body = new MemoryStream();
            List<byte> pending = new List<byte>();
            uint bits = 0;
            int count = 0;
            Action<bool> bit = delegate(bool on)
            {
                if (count == 32)
                {
                    Put32(body, bits);
                    body.Write(pending.ToArray(), 0, pending.Count);
                    pending.Clear(); bits = 0; count = 0;
                }
                if (on) bits |= 0x80000000u >> count;
                count++;
            };
            for (int i = 0; i < s.Mode.Length; i++)
            {
                if (!key)
                {
                    bit(s.Mode[i] != 0);
                    if (s.Mode[i] == 0) continue;
                }
                bit(s.Mode[i] == 4);
                if (s.Mode[i] == 4) for (int k = 0; k < 4; k++) pending.Add((byte)place[0][s.Index[i * 4 + k]]);
                else pending.Add((byte)place[1][s.Index[i * 4]]);
            }
            Put32(body, bits);
            body.Write(pending.ToArray(), 0, pending.Count);
            Chunk(ms, key ? 0x3000 : 0x3100, body);
        }
    }
}
