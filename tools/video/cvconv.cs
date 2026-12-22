/*
 * cvconv.cs - command line around installer/{Cinepak,CinepakEnc,AviIO,MovieEdits,MovieConvert}.cs, for development.
 * Part of an unofficial fan translation. Built by tools/video/build.ps1.
 *
 *   cvconv in.avi out.avi movies.dat           convert, as Setup does
 *   cvconv --dump-rgb in.avi out.rgb           decoded frames, rgb24
 *   cvconv --complete in.avi job out           see Complete.cs
 *   cvconv --edited in.avi out.rgb movies.dat [first last]   the edited pictures before they are encoded
 */
using System;
using System.IO;
using System.Threading.Tasks;
using EnglishSetup.Video;

static class CvConv
{
    static MovieEdit Edits(string dat, string avi)
    {
        MovieEdit e;
        using (FileStream fs = File.OpenRead(dat))
            if (!MovieEdit.Load(fs).TryGetValue(Path.GetFileName(avi).ToUpperInvariant(), out e)) throw new InvalidDataException("no edits for " + avi);
        return e;
    }

    static int Main(string[] a)
    {
        try
        {
            if (a.Length == 4 && a[0] == "--complete") return Completer.Run(a[1], a[2], a[3]);
            if (a.Length == 3 && a[0] == "--dump-rgb") return Dump(a[1], a[2], null, 0, int.MaxValue);
            if (a.Length >= 4 && a[0] == "--edited")
                return Dump(a[1], a[2], Edits(a[3], a[1]), a.Length > 5 ? int.Parse(a[4]) : 0, a.Length > 5 ? int.Parse(a[5]) : int.MaxValue);
            if (a.Length != 3 || a[0].StartsWith("--")) { Console.Error.WriteLine("usage: see tools/video/cvconv.cs"); return 2; }
            MovieConvertResult r = MovieConverter.Convert(a[0], a[1], Edits(a[2], a[0]), null);
            Console.WriteLine("{0}: {1} frames ({2} key, {3} original), {4:N0} -> {5:N0} bytes ({6:0.00}x), {7:0.0} s", Path.GetFileName(a[0]), r.VideoFrames,
                              r.KeyFrames, r.OriginalFrames, r.InputBytes, r.OutputBytes, (double)r.OutputBytes / r.InputBytes, r.Elapsed.TotalSeconds);
            return 0;
        }
        catch (Exception e) { Console.Error.WriteLine("cvconv: " + e); return 1; }
    }

    static int Dump(string avi, string to, MovieEdit edit, int first, int last)
    {
        AviFile f = AviFile.Read(avi);
        int vs = f.FindStream("vids"), n = 0;
        byte[] strf = f.Streams[vs].Strf;
        int w = (int)AviFile.RdU32(strf, 4), h = (int)AviFile.RdU32(strf, 8);
        if (edit != null)
        {
            CinepakDecoder one = new CinepakDecoder(w, h);
            foreach (AviChunk c in f.Chunks)
                if (c.StreamIndex == vs) { one.Decode(c.Data); if (edit.NeedsSource(n)) edit.SetSource(n, one.Rgb); n++; }
            edit.Prepare();
            n = 0;
        }
        CinepakDecoder dec = new CinepakDecoder(w, h);
        byte[][] batch = new byte[24][];
        int have = 0, start = 0;
        using (FileStream o = File.Create(to))
        {
            Action flush = delegate
            {
                if (edit != null) Parallel.For(0, have, CinepakEncoder.Threads, i => edit.Apply(start + i, batch[i]));
                for (int i = 0; i < have; i++) o.Write(batch[i], 0, batch[i].Length);
                have = 0;
            };
            foreach (AviChunk c in f.Chunks)
            {
                if (c.StreamIndex != vs) continue;
                dec.Decode(c.Data);
                if (n >= first && n <= last)
                {
                    if (have == 0) start = n;
                    batch[have++] = (byte[])dec.Rgb.Clone();
                    if (have == batch.Length) flush();
                }
                n++;
            }
            flush();
        }
        return 0;
    }
}
