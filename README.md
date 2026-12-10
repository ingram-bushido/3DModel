# 3DModel — 現在の引き継ぎ

## 現況（2026-12-10 JST）
- 工程00固定登録維持。STAGE01-EYES-001 revision36 / R-EYE-RESET-R00-P3。保存GLB実体rev33。R00/工程01未合格。導入順を板単体→2板→原本変更なしの配置へ修正。旧rev34帯状面/旧rev35眼・皮膚支持・合わせ込み案は不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存眼部・顔を維持し独立第4支持パーツを作らない。
- P0/P1/P2 CPU方式検証済み。原画寸法差許容・自然さ優先。P3固定B統合審査、板/両描画SHA完全一致再現、7方向CPUと原画・参考GLB実体比較。まぶた可視成分1全方向。上まつ毛下端と既存眼部上端の肌色帯を特定。原本暗色閾値比較の投影隙間中央値全方向0、B2〜6px(0.21〜0.64mm)、正面208/220列で>2px、原本24/220列。寸法差ではなく視覚接続不良。既存形状変更の根拠なし。
- P3/R00未合格。次は同一B板/UVでまつ毛下端と実眼部上縁の一貫した視覚接続設計1案。上輪郭・目尻・まぶた/肌/原本固定、完全一致や遮蔽0強制禁止、局所反復禁止。正式Blender/GPU/フィルタ/動作未検証、R01/Muse/工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回は環境切替でrev33不在→正本コード20418 bytes/SHA一致、rev33完全復元。3GLB/正面・右原画SHA一致、変更なし。毎回実体照合。rev33不在時はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpoint復元、参考不在時はfull_redesign.reference_accessを適用。参考ライブラリID libfile_e2072965895c8191b0d965286e274e19、現添付 file_000000009f748206be4463f07aeb5939。別チャットライブラリ取得未実証。
- 正式BLEND、67骨/保護属性/元画像/アクション・原本外形・固定登録維持。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- P3比較 r00_comparison.png 706815 bytes SHA-256 270ad427c5435ef4914434a270561389b0bf2c387dae0a36d0a91a8f0260be81、ローカル/チャット。Dropbox旧固定/一時比較保持、安全上書き不可。詳細design.json r00_layout_result。p3_integrated_audit.pyローカル保存、環境切替残存未証明。
