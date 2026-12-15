# Contributor guide / 開発者向けガイド

Use [Architecture](docs/ARCHITECTURE.en.md) for component ownership and [Instructions](docs/INSTRUCTIONS.en.md#local) for local checks. Keep the Japanese and English Markdown, scenarios, diagrams and slides aligned. Edit the Archify source in `docs/diagrams/<language>/map.json` and refresh its PNG and HTML together. The six-path player is `index.html`.

[構成](docs/ARCHITECTURE.md)と[ローカル確認](docs/INSTRUCTIONS.md#local)を参照してください。日英の説明、台本、構成図、スライドを一緒に更新します。Archify の編集元は `docs/diagrams/<言語>/map.json`、出力は PNG と HTML です。6経路の再生画面は `index.html` です。

Keep fixtures synthetic. Store credentials, rendered manifests and run state outside Git. Use an isolated cluster and an explicit context for live runs.

合成データだけを使い、認証情報、生成マニフェスト、セッション状態は Git の管理外に置きます。実行時は専用クラスタのコンテキストを明示します。
