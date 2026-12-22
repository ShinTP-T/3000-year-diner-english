/*
 * MovieConvert.cs - writes a copy of a Cinepak movie with English lettering. Sound and all other chunks are copied
 * unchanged, and so are the pictures without changes.
 * Part of an unofficial fan translation. C# 5, .NET Framework 4.
 *
 * Needs: Cinepak.cs, CinepakEnc.cs, AviIO.cs, MovieEdits.cs.
 */
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Threading.Tasks;

namespace EnglishSetup.Video
{
    public sealed class MovieConvertResult
    {
        public int VideoFrames, KeyFrames, OriginalFrames;     // OriginalFrames: copied as they are
        public long InputBytes, OutputBytes;
        public TimeSpan Elapsed;
    }

    public static class MovieConverter
    {
        /// <summary>The marker Setup and the tests look for: a stream name chunk that the original movies don't have.</summary>
        public const string Marker = "English lettering";

        sealed class Picture { public AviChunk Chunk; public byte[] Rgb, Wanted, Kinds, Entries; }

        /// <summary>
        /// Convert inPath to outPath. The output is written to a temporary file next to outPath and renamed at the end, so
        /// outPath is never left half-written. progress(frameDone, frameTotal) may be null.
        /// </summary>
        public static MovieConvertResult Convert(string inPath, string outPath, MovieEdit edit, Action<int, int> progress)
        {
            Stopwatch sw = Stopwatch.StartNew();
            MovieConvertResult res = new MovieConvertResult();
            res.InputBytes = new FileInfo(inPath).Length;
            AviFile avi = AviFile.Read(inPath);
            int vs = avi.FindStream("vids");
            if (vs < 0 || !CinepakDecoder.IsCinepak(avi.Streams[vs].Strf)) throw new InvalidDataException("the movie is not Cinepak");
            byte[] strf = avi.Streams[vs].Strf;
            int w = (int)AviFile.RdU32(strf, 4), h = (int)AviFile.RdU32(strf, 8);
            List<AviChunk> chunks = avi.Chunks.FindAll(c => c.StreamIndex == vs);
            int total = chunks.Count;
            if (edit.Width != w || edit.Height != h || edit.Frames != total) throw new InvalidDataException("the movie is not the expected one");

            // first pass: keep the frames that backgrounds are taken from
            CinepakDecoder dec = new CinepakDecoder(w, h);
            for (int i = 0; i < total; i++)
            {
                dec.Decode(chunks[i].Data);
                if (edit.NeedsSource(i)) edit.SetSource(i, dec.Rgb);
            }
            edit.Prepare();

            dec = new CinepakDecoder(w, h);
            CinepakEncoder enc = new CinepakEncoder(w, h);
            const int Batch = 24;
            for (int at = 0; at < total; at += Batch)
            {
                Picture[] batch = new Picture[Math.Min(Batch, total - at)];
                for (int i = 0; i < batch.Length; i++)
                {
                    dec.Decode(chunks[at + i].Data);
                    batch[i] = new Picture { Chunk = chunks[at + i], Rgb = (byte[])dec.Rgb.Clone(), Kinds = (byte[])dec.Kinds.Clone(),
                                             Entries = (byte[])dec.Entries.Clone() };
                }
                Parallel.For(0, batch.Length, CinepakEncoder.Threads, i =>
                {
                    batch[i].Wanted = batch[i].Rgb;
                    if (!edit.Changes(at + i)) return;
                    batch[i].Wanted = (byte[])batch[i].Rgb.Clone();
                    edit.Apply(at + i, batch[i].Wanted);
                });
                foreach (Picture p in batch)
                {
                    bool key;
                    byte[] d = enc.Encode(p.Chunk.Data, p.Rgb, p.Kinds, p.Entries, p.Wanted, out key);
                    if (ReferenceEquals(d, p.Chunk.Data)) res.OriginalFrames++;
                    p.Chunk.Data = d;
                    p.Chunk.IndexFlags = key ? AviFile.AVIIF_KEYFRAME : 0;
                    if (key) res.KeyFrames++;
                    res.VideoFrames++;
                    if (progress != null) progress(res.VideoFrames, total);
                }
            }
            avi.Streams[vs].Extra.RemoveAll(kv => kv.Key == "strn");
            avi.Streams[vs].Extra.Add(new KeyValuePair<string, byte[]>("strn", Encoding.ASCII.GetBytes(Marker + "\0")));

            string tmp = outPath + ".tmp";
            avi.Write(tmp);
            if (File.Exists(outPath)) File.Delete(outPath);
            File.Move(tmp, outPath);
            res.OutputBytes = new FileInfo(outPath).Length;
            res.Elapsed = sw.Elapsed;
            return res;
        }

        /// <summary>True if the file is a movie written by Convert.</summary>
        public static bool IsConverted(string path)
        {
            byte[] head = new byte[4096];
            int n;
            using (FileStream fs = File.OpenRead(path)) n = fs.Read(head, 0, head.Length);
            return Encoding.ASCII.GetString(head, 0, n).IndexOf(Marker, StringComparison.Ordinal) >= 0;
        }
    }
}
