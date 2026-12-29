# Neko Cursor Pets

[Studio](https://github.com/Laplace825/Neko-Cursor-Studio) · [Catalog / 角色目录](index.json) · [Contribute / 投稿](docs/contributing.md)

A community catalog of cursor pets for [Neko Cursor Studio](https://github.com/Laplace825/Neko-Cursor-Studio). Browse a pet, fetch its `.neko` pack and try it in the offline playground.

这里收录 Neko Cursor Studio 的社区宠物。选择喜欢的角色，下载 `.neko` 文件，拖进 Studio 网页就可以试养。

## Browse the catalog · 浏览目录

```sh
python3 scripts/pets.py list
```

Use Python 3.9+ from the catalog root. `Formula/` contains one JSON recipe per pet. `index.json` is the generated catalog. Artists host their releases and retain their artwork rights. [See the contribution guide](docs/contributing.md).

请在仓库根目录使用 Python 3.9 或更新版本。每只宠物在 `Formula/` 中有一份 JSON 配方，`index.json` 由它们生成。创作者自行托管角色包，作品权利归原作者所有。[查看投稿流程](docs/contributing.md)。

Catalog code is available under [MIT](LICENSE). Pet licenses are listed individually. [Studio validator and upstream credits](vendor/README.md).
