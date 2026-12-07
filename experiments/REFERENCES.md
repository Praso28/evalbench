# Published reference values (not re-verified here)

These numbers come from other people's papers and repos, found by web search on 7 Dec 2026.
I have **not** reproduced or re-verified any of them; they are context, not results of this repo.
Different papers use different verifier tolerances, which can move the last digits.

Circle packing, n = 26, maximise sum of radii in the unit square:

| source | reported sum of radii | note |
|---|---:|---|
| AlphaEvolve (Novikov et al., 2025), as cited in [CodeEvolve, arXiv 2510.14150](https://arxiv.org/pdf/2510.14150) | 2.63586276 | zero-tolerance verifier |
| [ShinkaEvolve, arXiv 2509.19349](https://arxiv.org/pdf/2509.19349) | 2.63597770931127 | checked with atol 1e-7 |
| [Packomania, csqv table](https://packomania.com/csqv/csqv.html), N = 26 row, read 7 Dec 2026 (page updated 17-Nov-2026) | 2.635983084919 | listed as best known; 78 contacts, 16 boundary, 10 core; no tolerance stated |

Aemon's YC page says it set a new n = 26 record for under $10 of compute; it gives no number there.

Circle packing, n = 32 (used only by the untuned check in [N32.md](N32.md)):

| source | reported sum of radii | note |
|---|---:|---|
| [Packomania, csqv table](https://packomania.com/csqv/csqv.html), N = 32 row, read 7 Dec 2026 (page updated 17-Nov-2026) | 2.939572771205 | listed as best known; 96 contacts, 18 boundary, 14 core; no tolerance stated |
