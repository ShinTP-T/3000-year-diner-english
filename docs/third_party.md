# Third-party code

The installer and the installed game contain no third-party code from this project. All files under `installer/` and `tools/` are
original project code under the MIT License; see [LICENSE.md](../LICENSE.md).

The movies of the game use the Cinepak format. Setup reads and writes this format with the project's own code,
`installer/Cinepak.cs` and `installer/CinepakEnc.cs`. FFmpeg was used during development to check the results; it is not part of
the release.
