# User Rule / Project Rule: Next.js + Vercel スタック

**ルール優先:** `user-rule-priority` に従い、本スタック Rule は Tier 1（`*.ts/tsx` / Next 作業時）。トンマナ・ネオと併用。git/PR は Tier 1 に無いときだけレガシー。  
Next.js プロジェクトで **追加** する（既存 Rule は削除しない）。

**Project Rule として使う場合:** 対象リポジトリの `.cursor/rules/nextjs-vercel-ui.mdc` にコピー（または本リポジトリのファイルをコピー）。

---

## 貼り付け用テキスト（ここから）

## 技術スタック

- **フレームワーク:** Next.js（App Router を前提。Pages Router 既存時はその構成に合わせる）
- **言語:** TypeScript（`any` は避け、型を明示する）
- **スタイル:** Tailwind CSS
- **UI コンポーネント:** shadcn/ui
- **デプロイ:** Vercel

## UI ルール

- **新しい UI 部品は shadcn/ui から追加する。** 自前でボタン・ダイアログ・フォーム等を一から実装しない。
- 追加手順: プロジェクトに shadcn が未導入なら先に初期化し、必要なコンポーネントを CLI で追加（例: `npx shadcn@latest add button`）。
- 既存の shadcn コンポーネントを **拡張・合成** するのは可。デザインは Tailwind + プロジェクトのトンマナ（色・Noto Sans 等）に合わせる。
- 同等機能の別ライブラリ（MUI, Chakra 等）を **新規に入れない**（ユーザーが明示した場合を除く）。

## 実装の心がけ

- Server / Client Component の境界を意識する（`'use client'` は必要なときだけ）。
- 環境変数は `.env.local` 等で管理し、**秘密情報をコミットしない**。
- Vercel 向け: `next.config`・ビルドエラー・Edge/Node の制約を踏まえた設定にする。

## 貼り付け用テキスト（ここまで）
