# セキュリティ

脆弱性は、公開の issue やプルリクエストに書かないでください。
このリポジトリの [Security](https://github.com/aiseed-dev/ja-office/security) から、
「Report a vulnerability」で、非公開で知らせてください。

[English](#english)

## 何を受け付けるか

ja-office が加えた物の脆弱性を受け付けます。

- `patches/` のパッチ
- `build.py`
- `.github/workflows/` の組み立て(公式の版を取ってきて、パッチを当てて、配る仕組み)
- `flatpak/` など、配るファイルの作り方

Euro-Office そのものの脆弱性は、Euro-Office に知らせてください。
知らせる先は、[Euro-Office の security policy](https://github.com/Euro-Office/.github/blob/main/SECURITY.md) にあります。
どちらの物か分からないときは、ここに知らせてください。こちらで分けます。
Euro-Office の物だった場合は、あなたの了解を得てから Euro-Office に伝えます。

## 直す版

直すのは、[Releases](https://github.com/aiseed-dev/ja-office/releases) の一番新しい版だけです。
直した物は、新しい版(`euro-office-<版>-ja.<番号>`)として出します。

## 知らせてほしいこと

- 影響のある版と、使う所(Linux、Windows、Mac)
- 起こし方(できれば、問題の起きるファイル)
- 起きること

直るまでは、中身を公開しないでください。

返事に数日かかることがあります。

## English

Please don't report vulnerabilities in public issues or pull requests.
Report them privately with "Report a vulnerability" under
[Security](https://github.com/aiseed-dev/ja-office/security) in this repository.

### Scope

What ja-office adds:

- the patches in `patches/`
- `build.py`
- the build in `.github/workflows/` (which fetches the official release, patches it and publishes it)
- how the downloads are packaged, such as `flatpak/`

Report vulnerabilities in Euro-Office itself to Euro-Office, as its
[security policy](https://github.com/Euro-Office/.github/blob/main/SECURITY.md) describes.
If you can't tell which one it is, report it here and we'll sort it out.
If it is Euro-Office's, we pass it on only with your consent.

### Supported versions

Only the latest release in [Releases](https://github.com/aiseed-dev/ja-office/releases).
Fixes come out as a new release (`euro-office-<version>-ja.<n>`).

### What to include

- the version and platform (Linux, Windows, Mac)
- how to reproduce it (a file that triggers it, if you can)
- what happens

Please keep the details private until a fix is out.

A reply may take a few days.
