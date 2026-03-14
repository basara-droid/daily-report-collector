
# daily-report-collector

Python、Google Gemini API、GitHub Actions を組み合わせた、サーバーレスな自動データ収集・加工システムです。

## 🌟 プロジェクトの概要
毎日決まった時間に外部APIから複数のデータ（為替、宇宙、名言など）を取得し、AIによる高度な翻訳処理を施した上で Google Sheets に自動集計します。
サーバーを自前で用意せず、GitHub Actions のみで完結する仕組みを構築しました。

## 🛠 機能とこだわり
- **マルチソース・データ取得**: 為替、宇宙、名言など性質の異なるAPIを統合。
- **インテリジェント翻訳**: Gemini APIを活用した文脈に沿った翻訳。
- **堅牢なエラーハンドリング**: 
  - AI翻訳が失敗した場合のバックアップ（LibreTranslate等）への自動切り替え機能を搭載。
  - APIのレスポンス遅延に備えたリトライ処理の実装。
- **完全自動化**: 毎日日本時間AM9:00に自動実行。

## 🛠　使用技術
- Python 3.10
- Requests（API通信）
- Pandas（データ処理）
- gspread / Google Sheets API（データ保存）
- Google Gemini API（AI翻訳）
- GitHub Actions（定期実行 / 自動化）

## 🏗 システムフロー
```text
[外部API] → [Requests/Pandas] → [Gemini API (翻訳)] → [Google Sheets]
                                     ↓
                             (失敗時のフォールバック翻訳)
