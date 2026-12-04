# Validation record

- Platform: Windows (local measured run).
- Scope: skills only; memory and transcripts omitted; export did not use --allow-private.
- Build: box build and skills-only export passed; exported image verified.
- Mount: copied image mounted into local stdio MCP with principal box:reader.
- MCP: knolo_search, knolo_get, knolo_verify, and knolo_status passed; query "RSS CSV published" returned and retrieved RSS pack content.
- Receipt: redacted query receipt exported without --pack-ref; receipt verify and cite passed.
- Independent parent validation on 2026-12-04: the complete reproduction passed again. Verification output is saved in verification.json, and citation output in verified-answer.json. Redacted caller fields and recordDigest are absent from the public receipt payload.
- Negative control: flipping one byte of a scratch image made receipt verify exit 1 with "Receipt bundle pack byte digest mismatch." The original image was unchanged. Scratch artifacts are excluded from publication.
- The MCP child was awaited on shutdown; a subsequent process check found no remaining receiver process for this pack.
- Image sha256: 0924865117f1d3732951403f59d6dce805dd6a0f34dd4c3c7782603fdf18436a
- Image stateRoot: sha256-af3e8881b7746e88f475c21c6cff233c1d8e0cebbdced16ac5190670871e8a3c
- No Hub upload, authentication, private scope, model call, RSS article archive, or customer data was used.
