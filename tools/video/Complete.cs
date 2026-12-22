/*
 * Complete.cs - development only (tools/video): finds out where the picture behind lettering can be seen in other frames.
 * Part of an unofficial fan translation. Original code.
 *
 * For every 4x4 cell hidden by lettering, the best place in the neighbouring frames is searched by comparing what is around
 * the cell. Only the places are written (translation/movies.dat holds no picture data).
 *   job  u16 masks, w*h bytes each (0/1); per frame of the movie u16 mask (65535: none);
 *        u16 targets: u16 frame, u16 mask, u8 reach x, y, u8 sources, u16 source frames...
 *   out  per target: u32 cells: u16 x, y, u16 source frame, u16 source x, y
 */
using System;
using System.Collections.Generic;
using System.IO;
using System.Threading.Tasks;
using EnglishSetup.Video;

static class Completer
{
    sealed class Target { public int Frame, Mask, Rx, Ry; public int[] Sources; public List<int[]> Cells = new List<int[]>(); }

    public static int Run(string aviPath, string jobPath, string outPath)
    {
        AviFile f = AviFile.Read(aviPath);
        int vs = f.FindStream("vids"), w = f.Width, h = f.Height;
        List<AviChunk> chunks = f.Chunks.FindAll(c => c.StreamIndex == vs);
        byte[][] masks; int[] maskOf = new int[chunks.Count];
        List<Target> targets = new List<Target>();
        HashSet<int> need = new HashSet<int>();
        using (BinaryReader r = new BinaryReader(File.OpenRead(jobPath)))
        {
            masks = new byte[r.ReadUInt16()][];
            for (int i = 0; i < masks.Length; i++) masks[i] = r.ReadBytes(w * h);
            for (int i = 0; i < maskOf.Length; i++) maskOf[i] = r.ReadUInt16();
            for (int n = r.ReadUInt16(); n > 0; n--)
            {
                Target t = new Target { Frame = r.ReadUInt16(), Mask = r.ReadUInt16(), Rx = r.ReadByte(), Ry = r.ReadByte() };
                t.Sources = new int[r.ReadByte()];
                for (int i = 0; i < t.Sources.Length; i++) need.Add(t.Sources[i] = r.ReadUInt16());
                need.Add(t.Frame);
                targets.Add(t);
            }
        }
        Dictionary<int, byte[]> pic = new Dictionary<int, byte[]>();
        CinepakDecoder dec = new CinepakDecoder(w, h);
        for (int i = 0; i < chunks.Count; i++) { dec.Decode(chunks[i].Data); if (need.Contains(i)) pic[i] = (byte[])dec.Rgb.Clone(); }
        byte[] none = new byte[w * h];
        Func<int, byte[]> mask = i => maskOf[i] == 65535 ? none : masks[maskOf[i]];
        Parallel.ForEach(targets, new ParallelOptions { MaxDegreeOfParallelism = Math.Max(1, Environment.ProcessorCount / 2) },
                         t => Solve(t, pic, mask, masks[t.Mask], w, h));
        using (BinaryWriter o = new BinaryWriter(File.Create(outPath)))
            foreach (Target t in targets)
            {
                o.Write((uint)t.Cells.Count);
                foreach (int[] c in t.Cells) foreach (int v in c) o.Write((ushort)v);
            }
        return 0;
    }

    static void Solve(Target t, Dictionary<int, byte[]> pic, Func<int, byte[]> maskOf, byte[] want, int w, int h)
    {
        byte[] me = (byte[])pic[t.Frame].Clone(), hidden = maskOf(t.Frame);
        byte[] state = new byte[w * h];                 // 2 seen, 1 filled in, 0 unknown
        for (int i = 0; i < state.Length; i++) state[i] = (byte)(hidden[i] != 0 || want[i] != 0 ? 0 : 2);
        List<int> cells = new List<int>();
        for (int y = 0; y < h; y += 4)
            for (int x = 0; x < w; x += 4)
            {
                bool any = false;
                for (int k = 0; k < 16; k++) any |= want[(y + k / 4) * w + x + k % 4] != 0;
                if (any) cells.Add(y * w + x);
            }
        Dictionary<int, int[]> chosen = new Dictionary<int, int[]>();
        const int Around = 10;
        List<int> again = new List<int>();
        for (int turn = 0; ; )
        {
            if (cells.Count == 0)
            {
                // go over all cells again, now that everything around them is known
                if (++turn > 3) break;
                cells.AddRange(again);
                again.Clear();
                if (cells.Count == 0) break;
                if ((turn & 1) == 0) cells.Reverse();
            }
            // the cell with the most known surroundings
            int best = 0, most = -1;
            for (int i = 0; turn == 0 && i < cells.Count; i++)
            {
                int cx = cells[i] % w, cy = cells[i] / w, n = 0;
                for (int y = Math.Max(0, cy - 6); y < Math.Min(h, cy + 10); y += 2)
                    for (int x = Math.Max(0, cx - 6); x < Math.Min(w, cx + 10); x += 2) n += state[y * w + x];
                if (n > most) { most = n; best = i; }
            }
            int at = cells[best], x0 = at % w, y0 = at / w;
            cells.RemoveAt(best);
            bool redo = turn > 0;
            // what is known around it
            List<int> ox = new List<int>(), oy = new List<int>(), ow = new List<int>();
            for (int y = -Around; y < 4 + Around; y++)
                for (int x = -Around; x < 4 + Around; x++)
                {
                    int px = x0 + x, py = y0 + y;
                    if (px < 0 || py < 0 || px >= w || py >= h || state[py * w + px] == 0) continue;
                    if (turn > 0 && x >= 0 && y >= 0 && x < 4 && y < 4 && state[py * w + px] == 1) continue;
                    bool near = x > -4 && x < 8 && y > -4 && y < 8;
                    if (!near && ((x ^ y) & 1) != 0) continue;
                    ox.Add(x); oy.Add(y); ow.Add((state[py * w + px] == 2 ? 2 : 1) * (near ? 3 : 1));
                }
            int m = ox.Count, total = 0;
            for (int i = 0; i < m; i++) total += ow[i];
            if (total < 40) continue;
            int[] ax = ox.ToArray(), ay = oy.ToArray(), aw = ow.ToArray();
            // places the neighbours came from
            double least = double.MaxValue;
            int[] found = null;
            List<int[]> hints = new List<int[]>();
            foreach (int d in new[] { -4, 4, -4 * w, 4 * w, -4 * w - 4, -4 * w + 4, 4 * w - 4, 4 * w + 4 }) { int[] c; if (chosen.TryGetValue(at + d, out c)) hints.Add(c); }
            Action<int, int, int, int> test = delegate(int src, int dx, int dy, int step)
            {
                int sx = x0 + dx, sy = y0 + dy;
                if (sx < 0 || sy < 0 || sx + 4 > w || sy + 4 > h) return;
                byte[] sm = maskOf(src), sp = pic[src];
                for (int k = 0; k < 16; k++) if (sm[(sy + k / 4) * w + sx + k % 4] != 0) return;
                double cost = 0;
                int used = 0;
                for (int i = step == 1 ? 0 : (dx & 1); i < m; i += step)
                {
                    int qx = sx + ax[i], qy = sy + ay[i];
                    if (qx < 0 || qy < 0 || qx >= w || qy >= h || sm[qy * w + qx] != 0) continue;
                    int a = (qy * w + qx) * 3, b = ((y0 + ay[i]) * w + x0 + ax[i]) * 3;
                    int e0 = sp[a] - me[b], e1 = sp[a + 1] - me[b + 1], e2 = sp[a + 2] - me[b + 2];
                    cost += aw[i] * (e0 * e0 + e1 * e1 + e2 * e2);
                    used += aw[i];
                }
                if (used * step < total * 0.55) return;
                cost = cost / used + 0.6 * Math.Abs(src - t.Frame);
                double alone = 12;
                foreach (int[] c in hints)
                    alone = Math.Min(alone, (c[2] == src ? 0 : 3) + (c[2] == src ? 1.5 * (Math.Abs(c[3] - c[0] - dx) + Math.Abs(c[4] - c[1] - dy)) : 0));
                cost += alone;
                if (cost < least) { least = cost; found = new[] { x0, y0, src, sx, sy }; }
            };
            List<int[]> places = new List<int[]>(hints);
            if (redo) places.Add(chosen[at]);
            foreach (int[] c in places)
                for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) test(c[2], c[3] - c[0] + dx, c[4] - c[1] + dy, 1);
            if (!redo) foreach (int src in t.Sources)
                for (int dy = -t.Ry; dy <= t.Ry; dy += 2) for (int dx = -t.Rx; dx <= t.Rx; dx += 2) test(src, dx, dy, 3);
            if (found == null) continue;
            int[] f0 = found;
            least = double.MaxValue;
            for (int dy = -2; dy <= 2; dy++) for (int dx = -2; dx <= 2; dx++) test(f0[2], f0[3] - x0 + dx, f0[4] - y0 + dy, 1);
            if (least == double.MaxValue) continue;
            chosen[at] = found;
            again.Add(at);
            byte[] fp = pic[found[2]];
            for (int k = 0; k < 16; k++)
            {
                int d = (y0 + k / 4) * w + x0 + k % 4, s = (found[4] + k / 4) * w + found[3] + k % 4;
                if (state[d] == 2) continue;
                state[d] = 1;
                for (int c = 0; c < 3; c++) me[d * 3 + c] = fp[s * 3 + c];
            }
        }
        t.Cells.AddRange(chosen.Values);
    }
}
