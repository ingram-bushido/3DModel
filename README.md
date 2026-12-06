# 3DModel — 現在の引き継ぎ

## 現況（2026-12-06 JST）
- 工程00新登録維持。右目上側開口縁R-UPPER-RIM-001（rev13形状）部分合格。工程01未合格、工程02以降禁止。
- STAGE01-EYES-001 revision 17 / R-LOWER-RIM-001 右目下側開口縁の構築 / READY。下縁1本のみ。採用上縁は固定。AGENTS.md恒久仕様、working/task.md現行指示。

## 採用登録・保護
- 3120px/m、u=3120(x cosθ+y sinθ)+du、v=-3120z+dv。θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。rev11 b577705で採用、変更禁止。
- 原本 original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。原画・身体primitive0・非対象顔・67骨/逆バインド・画像/アクション・上縁保護。

## 最新審査・再開点
- rev15 muse-work ad76e93 / JSON blob dc62a623ba0d229fa913943de93ce5644ecd553b。形状rev13 0e56789 / working/character_rebase.blend / 11826444 bytes / SHA-256 5c9d605df11816019e4e73c9c12c0f47dab753d8f1cbf5616a37351331b70e45。比較元rev12 06d5493 / 11822979 bytes / SHA-256 71893bb351cd6d21b3d89687b8a7d924b1291a1e7690192865a17a6b6dcb5ab5。
- rev16添付両実体SHA一致。GPT直接SDNA解析：各73883ブロック/109 IDグループ、29 Object/13 Mesh/67 Bone/9 Key/11 Material/13 Image/6 Action。上縁11v/10e/0f、返却座標・辺接続一致。非対象保存データ不変（セッション/GUI/再計算メタデータ、等価NLA参照アドレス差のみ）。上縁texspace loc/sizeは形状に追従。Blender実行環境なし、直接保存データ解析＋Muse再読込証拠で部分合格。
- 既審査rev13画像・独立投影・原本静的メッシュ全辺交差0件。正面61点/側面28点のGPT独立計測正面1.02/1.44%、側面1.20/1.44%（幅33.334mm）。可視区間限定、隠れた端部/将来支持面は未検証。

## 現行作業
- Rim_R_lowerのみGUI構築。下側実開口縁の正面/側面可視境界、隠れた端部、奥行きを設計。上縁の両端に接続予定座標を一致させるが溶接・面構築禁止。原画双方向2%目標、上下縁・身体交差、曲率、保護差分を検証。固定BLEND/JSON/比較PNG返却、実画像とBLEND実体をチャットに添付、リモート照合後停止。

## 未検証
- リモートPNG実体独立照合、Blenderの実行評価・統合・支持面/皮膚・Blink/gaze・UE5未検証。rev7 Patch_R/L未採用、diagnostic_rebase.glbはrev5旧版。履歴はGitのみ。
