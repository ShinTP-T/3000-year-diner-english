// Some of the game's movies show Japanese or Chinese lettering. Setup installs the original files, then writes copies with
// English lettering (Cinepak, as the originals) and swaps them in. If that fails, the original stays and Setup reports a
// warning; the install itself does not fail.
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using EnglishSetup.Video;

namespace EnglishSetup
{
    public static class MovieHook
    {
        static Dictionary<string, MovieEdit> edits;

        // progress: 0..100. Throws on failure.
        public static void Convert(MovieInfo m, string srcPath, string dstPath, Action<int> progress)
        {
            if (edits == null)
                using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("movies.dat"))
                    edits = s == null ? new Dictionary<string, MovieEdit>() : MovieEdit.Load(s);
            MovieEdit edit;
            if (!edits.TryGetValue(System.IO.Path.GetFileName(m.Path).ToUpperInvariant(), out edit))
                throw new InvalidDataException("no English lettering for this movie");
            MovieConvertResult r = MovieConverter.Convert(srcPath, dstPath, edit,
                delegate(int done, int total) { if (total > 0) progress((int)(done * 100L / total)); });
            if (r.VideoFrames != m.Frames || !MovieConverter.IsConverted(dstPath))
                throw new InvalidDataException("the converted movie has " + r.VideoFrames + " frames, expected " + m.Frames);
        }
    }
}
