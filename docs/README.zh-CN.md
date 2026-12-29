# Neko Cursor Pets

[English](../README.md) · [Neko Cursor Studio](https://github.com/Laplace825/Neko-Cursor-Studio) · [角色索引](../index.json) · [投稿指南](contributing.md)

**给你的鼠标找个新玩伴。** 先在 Studio 网页里试养，喜欢了再加进 Mac 菜单栏。

## 认识泡芙 Pip

![薄荷色虎斑猫跑动、用头顶蓝色毛线球、开心和睡觉的六种姿势](images/pip.png)

泡芙是一只慵懒的薄荷色虎斑猫。你拖动文件时，它会帮你顶起蓝色毛线球。追累了，有时还会半路趴下打个盹。

| 宠物 | 版本 | 角色包 | 许可 |
| --- | --- | --- | --- |
| [泡芙 Pip](../Formula/laplace825/pip.json) | 1.0.0 | 692 帧 · 11.1 MiB · 最低 Studio 0.5.2 | [MIT](../vendor/studio/LICENSE) |

### 在宠物画廊试养

在 Studio 0.6.0 目录运行 `zsh scripts/studio preview`，打开终端显示的地址。点击「宠物画廊」，搜索「Pip」，再点「试养」。两个仓库在同一目录时可选「本地」，也可切换到「GitHub」浏览在线目录。[画廊使用指南](https://github.com/Laplace825/Neko-Cursor-Studio/blob/main/docs/guidance.zh-CN.md#宠物画廊)

### 在本地试养

泡芙使用 [Studio 0.5.3](https://github.com/Laplace825/Neko-Cursor-Studio/tree/61f6d7e76f65acfdab9abfb878e8e6ede9c7b3f5) 的内置素材生成。Studio 0.6.0 也能生成完全一致的角色包。若今后素材变化导致 SHA-256 不符，可使用上方链接中的原始版本复现。将两个仓库放在同一目录下，或将下方的 Studio 路径改成实际位置。在 Pets 仓库根目录使用 Python 3.9 或更新版本执行以下命令。

```sh
python3 scripts/pets.py list
python3 scripts/pets.py fetch laplace825/pip --studio ../neko-cursor-studio -o dist/Pip-1.0.0.neko
open ../neko-cursor-studio/assets/web/index.html
```

把 `dist/Pip-1.0.0.neko` 拖进网页，再拖一下示例文件，就能看到蓝色毛线球。点击「结束试养」可以切回之前的角色。想让它常驻菜单栏，请参考[给五猫版添加宠物](https://github.com/Laplace825/Neko-Cursor-Studio/blob/main/docs/guidance.zh-CN.md#给五猫版添加宠物)。生成命令会校验完整角色包，已有文件不会被覆盖。

## 目录怎么用

每个 ID 对应 `Formula/` 下的一份 JSON 配方和 `Previews/` 中的一张小图。社区作者将带版本号的 `.neko` 文件放在自己的 GitHub Releases，用户运行 `python3 scripts/pets.py fetch 作者名/角色名` 就能获取。泡芙是本地示例，使用已有 Studio 素材即可生成。

工具在保存前会校验整包 SHA-256、元数据、封面和所有动作帧。制作或更新自己的角色请看[投稿指南](contributing.md)。

[目录代码 · MIT](../LICENSE) · [Studio 校验器](../vendor/README.md) · [安全反馈](SECURITY.md) · [素材署名](../vendor/studio/assets/template/THIRD_PARTY_NOTICES.md)。每只宠物按各自的许可分发。
