# 3DModel — 現在の引き継ぎ

## 現況（2026-12-06 JST）
- 工程00新登録維持。工程01未合格、右目上側開口縁rev13形状設計採用・部分合格保留。工程02以降禁止。
- STAGE01-EYES-001 revision 16 / R-UPPER-RIM-001 独立検証用BLEND実体のユーザー向け返却 / READY。ユーザー明示指示による既存2実体の引き渡しのみ。造形禁止。AGENTS.md恒久仕様、working/task.md現行指示。

## 採用登録・保護
- 3120px/m、u=3120(x cosθ+y sinθ)+du、v=-3120z+dv。θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。rev11 b577705で採用、変更禁止。
- 原本 original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。原画・身体primitive0・非対象顔・67骨/逆バインド・画像/アクション保護。

## 最新審査・再開点
- rev15 muse-work ad76e93 / 入力main 9be7d0a / JSON blob dc62a623ba0d229fa913943de93ce5644ecd553b。記録訂正合格、差分JSONのみ。rev13添付比較画像・独立投影確認済み。原本静的メッシュ対返却座標の全辺交差0件。
- 正面61点1131..1198px、1199..1203未測定、側面28点1381..1412px。GPT独立再計測：正面0.339493/0.480913mm（1.02/1.44%）、側面0.399191/0.481103mm（1.20/1.44%）。幅33.334mm、提供区間2%目標達成。旧定義超過・除外根拠はJSON保持。再造形不要。

## 今回の引き渡し
- 修正前 muse-work 06d5493 / working/character_rebase.blend / 11822979 bytes / SHA-256 71893bb351cd6d21b3d89687b8a7d924b1291a1e7690192865a17a6b6dcb5ab5。
- 修正後 muse-work 0e56789 / working/character_rebase.blend / 11826444 bytes / SHA-256 5c9d605df11816019e4e73c9c12c0f47dab753d8f1cbf5616a37351331b70e45。
- Museは既存実体をSHA照合し、ユーザーが取得できる2件の添付 character_rebase_rev12.blend / character_rebase_rev13.blend として返却。添付名のみ識別、バイト不変。リポジトリへの新規ファイル追加・既存成果物更新不要。添付不可なら制約明記し停止。

## 未検証・停止条件
- GPT側のBLEND実体受領・独立読込・保護差分は未完。ユーザー向け添付とGPT受領を区別。部分合格前に下縁・支持面・左目・他部品禁止。rev7 Patch_R/L未採用、diagnostic_rebase.glbはrev5旧版。皮膚・Blink/gaze・UE5未合格/未検証。履歴はGitのみ。
