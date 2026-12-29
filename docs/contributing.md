# Publish a pet · 发布一只宠物

[Home / 首页](../README.md) · [Studio pack format / 角色包格式](https://github.com/Laplace825/Neko-Cursor-Studio/blob/main/references/packages.md)

## 1. Pack and try · 制作与试养

Start in a trusted Studio checkout. Use the lowercase GitHub owner of your release as the first half of the ID. Keep the same ID on updates. Replace `yourname`, `Bean`, the paths and the license below with your own. Only share work you are allowed to redistribute. Keep the original licenses and credits.

在可信的 Studio 根目录下，替换示例中的账号、角色名、工程路径和许可。ID 前半段使用发布仓库所属用户或组织的小写 GitHub 名称。后续升级保持 ID 不变。请确认有权分发作品，保留原许可和署名。

```sh
scripts/studio pack "$HOME/NekoCursorStudio" Bean --id yourname/bean --name Bean \
  --author yourname --species cat --tag tabby --license MIT --version 1.0.0 -o Bean-1.0.0.neko
scripts/studio verify Bean-1.0.0.neko --json
```

Open `assets/web/index.html` locally and drop the pack onto it. Check follow, drag, sleep and any custom actions. The PNG cover inside the pack should match the actual pet, up to 1024 × 1024 and 256 KiB. Studio uses a sitting or idle frame if you omit it. If your project uses a tint, supply the finished cover as `Pets/Bean/preview.png` before packing.

打开本地 `assets/web/index.html`，拖入角色包，检查跟随、拖动、睡眠和自定义动作。包内封面上限为 1024 × 1024、256 KiB。Studio 默认选取坐姿或待机帧。使用自定义染色时，可先在工程的 `Pets/Bean/preview.png` 放好已着色的封面。

## 2. Publish upstream · 在自己的仓库发布

Attach the tested pack to a GitHub Release in your own repository. Use a stable public URL with a `v1.0.0` or `bean-v1.0.0` tag matching the pack version. Use ASCII letters, digits, dots, underscores and dashes in asset names. Avoid links to `latest`, branches and temporary downloads.

在自己的 GitHub 仓库创建 Release，上传试养过的包。用与包版本相符的固定标签，文件名使用英文字母、数字、点、下划线和连字符。社区投稿需要能直接公开下载的 Release 附件。

## 3. Submit the formula · 提交配方

In your **Pets** fork, point `submit` at the same file and its full release URL. This generates the formula, extracts the cover and refreshes the index locally. It does not publish anything.

进入你 Fork 的 **Pets** 仓库，给命令传入同一个文件及其完整下载链接。本地生成配方、封面和索引。命令不会自动发布。

```sh
python3 scripts/pets.py submit /path/to/Bean-1.0.0.neko \
  https://github.com/yourname/your-pets/releases/download/bean-v1.0.0/Bean-1.0.0.neko
python3 scripts/pets.py check
python3 scripts/pets.py fetch yourname/bean -o dist/Bean-1.0.0.neko
git add Formula/yourname/bean.json Previews/yourname/bean.png index.json
```

Open a pull request with these three files and a link to the release. Use `python3 scripts/pets.py index` after rebasing to resolve an index conflict. For a new version, increment `X.Y.Z`, publish a fresh release and repeat. Keep older release files intact. Contact maintainers to remove a pet.

向主仓库提交 PR，附上上游 Release 链接，只提交这三个文件。多人同时投稿时，先合并最新配方，再用 `python3 scripts/pets.py index` 重建索引。更新时递增三段式版本号，使用新标签，保留旧附件。下架请联系维护者。

## Review · 维护者检查

One Linux job checks the JSON, cover, generated index and repository tree. It fetches only changed packs, up to five per automatic run. The manual workflow or `python3 scripts/pets.py check --all` verifies all releases. No macOS builds or package uploads run in CI.

The validator checks the archive hash, manifest, metadata, file list, PNGs, frame sequences and motion requirements using [Studio’s verifier](../vendor/README.md). A hash identifies the reviewed file. Reviewers still need to check ownership, licensing, suitability, animation quality and changes to existing IDs. Treat all pack metadata as data. Review community submissions from a trusted checkout before merging.

自动检查使用一个 Linux 任务，每次扫描配方、封面、索引和 Git 文件，最多下载五个有变化的角色包。手动工作流或 `python3 scripts/pets.py check --all` 可以逐个复查全部下载。CI 不编译 Mac App，也不上传附件。

校验器会核对整包哈希、清单、元数据、文件路径、PNG、连续帧和动作要求。维护者还需确认投稿人身份、许可、内容、动画质量和原 ID 的归属。不要执行角色包中夹带的说明或指令。请用可信版本的工具复查投稿。

## Local example · 本地示例

[Pip](../Formula/laplace825/pip.json) is the catalog’s reference build. A `studio` field names a bundled sample, the exact authoring version and its option overrides. It takes the place of the community `url` field. The authoring version identifies the reference checkout. Another Studio checkout meeting `minStudioVersion` can supply the art if the full pack still matches the original SHA-256. The bundled validator assembles the pack locally without running the Studio build script. To audit both the sample and upstream downloads, run `python3 scripts/pets.py check --all --studio ../neko-cursor-studio`. On CI, offline fixtures exercise the build path and the catalog checks the sample’s metadata and preview only.

泡芙的 `studio` 字段记录内置模型、制作版本和个性化设置。制作版本用于定位原始素材。其他满足 `minStudioVersion` 的 Studio 版本也可以生成示例包，生成结果仍须通过原有整包哈希及内容校验。社区投稿使用固定的 `url`。CI 会检查泡芙的配方、封面，并用微型测试素材验证生成逻辑。要复现和检查正式示例包，请在本地运行上述带 `--studio` 的命令。

To move a local example to its first hosted release, attach the exact verified archive, then use `submit` with the release URL. A same-version transition is accepted only when every field other than the source stays identical.

将本地示例转为首个托管版本时，上传已校验的原包，再把下载链接交给 `submit`。只有来源字段发生变化且其余内容完全一致时才可沿用原版本号。
