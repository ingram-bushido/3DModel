# 3DModel — 現在の引き継ぎ

## 現況（2026-12-10 JST）
- 工程00固定登録維持。STAGE01-EYES-001 revision36 / R-EYE-RESET-R00-P3。保存GLB実体rev33。R00/工程01未合格。導入順を板単体→2板→原本変更なしの配置へ修正。旧rev34帯状面/旧rev35眼・皮膚支持・合わせ込み案は不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存眼部・顔を維持し独立第4支持パーツを作らない。
- P0/P1/P2 CPU方式検証済み。P3独立板各30v/20quad・原本未編集の静止配置交差0はGit 576ad4a9cfed3bc9dd70edfd87348789f796ecc6。今回形状/配置/UV/板仮描画不変、元画像コピーだけで既存暗色を分離。右眼周囲画像37変更37327texel、身体画像31の目尻変更1293texel（実UV交差4面のみ）、マスク外/α変更0。右眼範囲の暗色閾値 正面6505→0、右3920→0、45°7124→0。テクスチャ分離成立、原本形状変更の必要性未実証。
- P3/R00未合格。肌補完跡、淡色斑、板描画の穴/荒れ・側面の自然さ未達。次は現行独立板形状/配置を維持して正面/右原画からUV仮描画を整え、側面/斜めを評価。原本/rev33変更禁止。正式Blender/GPU/フィルタ/UV/動作未検証、R01/Muse/工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回3実体の作業前後SHA一致、変更なし。毎回実体照合。rev33不在時はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpoint復元、参考不在時はfull_redesign.reference_accessを適用。参考ライブラリID libfile_e2072965895c8191b0d965286e274e19、現添付 file_000000009f748206be4463f07aeb5939。別チャットライブラリ取得未実証。
- 正式BLEND、67骨/保護属性/元画像/アクション・原本外形・固定登録維持。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- P3比較 r00_comparison.png 834120 bytes SHA-256 4eec7daf9cee3c8909aa38336b87e2b7c4060b20453a2d2e084c49617e78ded9、ローカル/チャット。Dropbox旧固定/一時比較保全、安全上書き不可、別名追加禁止。詳細design.json r00_layout_result、前回配置はGit 576ad4a9cfed3bc9dd70edfd87348789f796ecc6。
