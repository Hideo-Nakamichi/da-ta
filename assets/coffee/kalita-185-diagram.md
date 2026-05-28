# コーヒーの美味しい淹れ方（カリタ Wave 185・3杯以上）

> grill-me 合意 + トンマナ（色・Noto Sans）+ ネオ  
> パレット: メイン `#C5C6C7` / サブ `#1A365D` / `#DD6B20`

## 一行要約

平日朝・再現性重視。**粉 30g / 湯 480〜510ml / 95°C / Wave 185** から始め、味で挽き・湯温だけ調整する。

## セット

| 項目 | 内容 |
|------|------|
| ドリッパー | カリタ Wave **185** |
| ミル | コーヒー用（直前に挽く・中細挽き寄り） |
| ケトル | 温度設定つき細口 **95°C** 起点 |
| 計量 | スケール |
| 豆 | 浅煎り・シングルオリジン |
| 杯数 | **3杯以上** / 回 |

## フロー図

```mermaid
%%{init: {'theme':'base', 'themeVariables': {
  'primaryColor': '#C5C6C7',
  'primaryTextColor': '#1A365D',
  'primaryBorderColor': '#1A365D',
  'lineColor': '#1A365D',
  'secondaryColor': '#1A365D',
  'tertiaryColor': '#FFFFFF',
  'noteBkgColor': '#A0AEC0',
  'noteTextColor': '#1A365D',
  'fontFamily': '"Noto Sans JP", "Noto Sans", sans-serif'
}}}%%
flowchart TD
  subgraph setup [準備]
    A[浅煎り豆\n直前に挽く 中細挽き寄り]
    B[粉 30g / 湯 480〜510ml\nスケールで量る]
    C[ケトル 95°C\n温度設定で予熱]
  end
  subgraph brew [カリタ Wave 185]
    D[Wave 専用ペーパー\nリンス＆ドリッパー温め]
    E[蒸らし 30秒\n湯 約60ml]
    F[1注目 → 2注目 → 3注目\n細く一定の流れ]
    G[合計 3:00〜3:30\nドリップ完了まで]
  end
  subgraph serve [提供]
    H[3杯に分ける\nマグへ注ぐ]
  end
  subgraph tune [調整ループ]
    I{味のチェック}
    J[薄い → 挽き細かく\nまたは湯温 +1°C]
    K[えぐい → 挽き粗く\nまたは湯温 -1°C]
    L[バランス OK → 完成]
  end
  A --> B --> C --> D --> E --> F --> G --> H --> I
  I -->|薄い| J --> F
  I -->|えぐい| K --> F
  I -->|OK| L
```

## 注ぎの目安

| 回 | 湯量 | ポイント |
|----|------|----------|
| 蒸らし | 約 60ml | 粉全体が湿る |
| 1注目 | 約 150ml | 中心からゆっくり |
| 2注目 | 約 150ml | 円を描く |
| 3注目 | 残り | 合計 480〜510ml |

## 調整

| 味 | 操作 |
|----|------|
| 薄い | 挽きを少し細かく / 湯温 +1°C |
| えぐい | 挽きを少し粗く / 湯温 -1°C |
