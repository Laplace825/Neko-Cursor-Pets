# Neko Cursor Pets

[简体中文](docs/README.zh-CN.md) · [Neko Cursor Studio](https://github.com/Laplace825/Neko-Cursor-Studio) · [Catalog JSON](index.json) · [Share a pet](docs/contributing.md)

**Find a new companion for your cursor.** Browse a pet’s recipe, try it in Studio, then decide whether to add it to your Mac.

## Meet Pip

![Pip, a mint tabby, runs, pushes blue yarn and curls up for a nap](docs/images/pip.png)

Pip likes to push a blue ball of yarn from file to file. Sometimes the nap comes first.

| Pet | Version | Pack | License |
| --- | --- | --- | --- |
| [Pip · mint tabby](Formula/laplace825/pip.json) | 1.0.0 | 692 frames · 11.1 MiB · Studio 0.5.2+ | [MIT](vendor/studio/LICENSE) |

### Try Pip in Pet Gallery

From the Studio 0.6.0 folder, run `zsh scripts/studio preview` and open the printed address. Click **Pet Gallery**, search for **Pip**, then click **Try**. Choose **Local** for a sibling Pets checkout or **GitHub** for the online catalog. [Gallery guide](https://github.com/Laplace825/Neko-Cursor-Studio/blob/main/docs/guidance.md#pet-gallery)

### Try Pip offline

Pip’s recipe reuses the art in [Studio 0.5.3](https://github.com/Laplace825/Neko-Cursor-Studio/tree/61f6d7e76f65acfdab9abfb878e8e6ede9c7b3f5). Studio 0.6.0 reproduces the same pack. If later artwork changes, use the linked original checkout to match the pinned SHA-256. Put the two checkouts side by side or change the `--studio` path below. Run these commands with Python 3.9+ from the Pets folder.

```sh
python3 scripts/pets.py list
python3 scripts/pets.py fetch laplace825/pip --studio ../neko-cursor-studio -o dist/Pip-1.0.0.neko
open ../neko-cursor-studio/assets/web/index.html
```

Drag `dist/Pip-1.0.0.neko` onto the playground. Move the sample file to see the blue yarn. **End trial** returns to your previous pet. To keep Pip, follow [Studio’s import guide](https://github.com/Laplace825/Neko-Cursor-Studio/blob/main/docs/guidance.md#add-pets-to-the-five-cat-app). The command verifies the whole pack and refuses to overwrite existing files.

## How it works

Each ID maps to one JSON recipe in `Formula/` and a small PNG in `Previews/`. Community creators host versioned `.neko` files on their own GitHub Releases. For those pets, run `python3 scripts/pets.py fetch owner/slug`. Pip is the local example and needs only the Studio files above.

The catalog checks SHA-256, metadata, the cover and all frames before saving a pack. [Submit a pet or update an existing recipe](docs/contributing.md).

[Catalog code · MIT](LICENSE) · [Studio validator](vendor/README.md) · [Security policy](docs/SECURITY.md) · [Art credits](vendor/studio/assets/template/THIRD_PARTY_NOTICES.md). Each pet has its own license.
