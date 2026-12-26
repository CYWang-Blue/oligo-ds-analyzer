# DS Profile Simulator v1 release review

## Decision

Approved for publication to the development branch. No blocking findings remain for the reviewed scope. Hosting and production readiness are separate decisions. This decision concerns software behavior only and establishes no product acceptance criteria.

The reviewed executable and verification revision is 933d0ece2f9871ca4b59feb13076c06b48e3e713. The subsequent release record changes documentation only.

## Independent evidence

The milestone reviewer reported 78 passing tests on the preceding R5 baseline. The final independent reviewer checked the candidate source, 58 archive checksums and seven synthetic exports covering 169 rows. They reported 66 prior exact-arithmetic cases and nine further complete transfers at 2, 17 and 64 peaks across three exponent scales. Checks included positive subtotal underflow, S/R overflow, incompatible sparse replicates across four seeds, whole-row closure, retention of input strings in three exports and the distinction between modeled allocation and observed grouping. The reviewer found no new scientific assumption or release blocker.

The final reviewer used separate calculations, source inspection and export replay. They did not run pytest, Streamlit or a browser. Their evidence is distinct from the developer results below.

## Developer evidence and limits

The local workflow exited zero with 78 regression cases and 35 developer checks. Chromium exercised the standalone launcher at widths 1366 and 390. All fourteen numeric CSV members matched the R5 baseline. The workflow checked dependency compatibility, selected direct calls and a loopback smoke run. See VERIFICATION.md for reproduction.

Two additional standalone AppTest runs checked extreme synthetic inputs. With an early percentage near 1e-198, finite S/R near 5e199 can overflow the sample variance calculation. A late reference percentage near 1e-308 compared with 50% can overflow relative change. Both runs displayed a numeric range error and removed the download control without an uncaught exception. These ranges remain unsupported. Neither case changes the definition of zero early area.

Hosted performance, concurrent sessions, physical mobile devices and a full security audit were outside this review.
