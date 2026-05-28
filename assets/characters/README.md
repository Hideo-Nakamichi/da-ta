# キャラクターイラスト（ネオ）

12枚配置済み。意味・使い分けは **`characters-registry.md`** を正とする。

## ファイル一覧

| ファイル | スロット |
|----------|----------|
| `greet.png` | 歓迎 |
| `explain.png` | 説明 |
| `celebrate.png` | 完了 |
| `approve.png` | 検品OK |
| `shield-ok.png` | 承認・安全 |
| `caution.png` | 注意 |
| `review.png` | レビュー |
| `think.png` | 思考 |
| `clarify.png` | 確認 |
| `processing.png` | 処理中 |
| `idle.png` | 待機 |
| `next.png` | 次の一手 |

## 変更したとき

1. `characters-registry.md` を編集
2. 必要なら `usage-map.md` を更新
3. Skill 同期:

```bash
cp "/Users/livelead/src/USERS RULE/.cursor/skills/output-characters/"*.md \
   "/Users/livelead/.cursor/skills/output-characters/"
```
