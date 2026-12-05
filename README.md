# 3DModel — 現在の引き継ぎ

## 現況（2026-12-05 JST）
- 工程00新登録維持。工程01未合格、右目上側開口縁rev13形状設計採用・部分合格保留。工程02以降禁止。
- STAGE01-EYES-001 revision 14 / R-UPPER-RIM-001 rev13形状の最終検証資料返却 / READY。形状変更禁止。実BLENDの直接添付と既存検証資料の不足補完のみ。AGENTS.md恒久仕様、working/task.md現行指示。Muse GUI造形・GPT逐次審査、Python自動造形禁止。

## 採用登録・保護
- 3120px/m、u=3120(x cosθ+y sinθ)+du、v=-3120z+dv。θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。rev11 b577705 / JSON blob dfc755dc12a904f1b5842d40695e8720a671a8b5で採用。変更禁止。
- 原本 original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。GPT添付実体SHA一致。原画・身体primitive0・非対象顔・67骨/逆バインド・画像/アクション保護。

## 再開点・審査
- rev13 muse-work 0e56789 / 入力main b7ba727 / JSON blob 68ac1ca773ea425c62a6d3baec5514c0bd58f8e2。working/character_rebase.blend 11826444 bytes / SHA-256 5c9d605df11816019e4e73c9c12c0f47dab753d8f1cbf5616a37351331b70e45、LFSポインタ一致。11頂点/10辺/0面。非対象不変・全辺交差0件・HTTPS再取得SHA一致はMuse報告。
- GPT独立投影で目尻曲率・側面虹彩横断・深度逆行改善を確認。原本GLB静的シーン9可視メッシュに対する返却座標10辺の交差0件。rev13可視境界の平均 正面0.415/0.488mm（1.24/1.46%）、側面0.455/0.457mm（1.36/1.37%）。v2 50.5→8.4度。旧定義trace→chain正面0.839mm/側面0.973mm、追加除外点と旧計測値差の照合必要。隠れた設計延長は未測定。形状再調整不要。
- GPT環境で直接GitHub取得不可、BLEND実体・保護差分・リモートPNG実体独立照合未完。今回実BLENDの直接添付を指示。既存トレースの全原画座標・除外点・接続・未丸め座標・比較条件のみ不足補完、形状と登録値維持。既存比較PNGは原則不変。固定JSON更新、再取得照合後停止。

## 未検証
- rev7 Patch_R/L未採用、支持面未構築。下縁/左目/他部品への着手禁止。diagnostic_rebase.glbはrev5旧版（SHA b75f017fcabe49f470fec356ac612c46f67185ea81e35eae6f4045837e58ab0d）。皮膚・Blink/gaze・UE5未合格/未検証。履歴はGitのみ。
