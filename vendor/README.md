# Studio package validator

These five files come unchanged from [Neko Cursor Studio 0.5.3](https://github.com/Laplace825/Neko-Cursor-Studio/tree/61f6d7e76f65acfdab9abfb878e8e6ede9c7b3f5). They let a Linux runner validate the same files as the Mac without checking out Studio, downloading its art or using a cross-repository credential.

- `scripts/neko.py` validates the archive, PNGs, motion settings and file hashes.
- `assets/pack.json` and `VERSION` define limits and compatibility.
- [License](studio/LICENSE) and [credits](studio/assets/template/THIRD_PARTY_NOTICES.md) accompany the source.

When updating, review all five files against one Studio commit and update this link. Run the tests and verify a known pack with both tools. Keep local catalog policies in `scripts/pets.py`.

校验器取自上方固定的 Studio 提交。升级时同步这五个文件，用两端工具交叉校验同一角色包，目录规则单独维护。
