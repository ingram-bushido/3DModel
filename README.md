# 3DModel — 現在の引き継ぎ

## 現況（2026-12-10 JST）
- 工程00固定登録維持。STAGE01-EYES-001 revision36 / R-EYE-RESET-R00-P3。保存GLB実体rev33。R00/工程01未合格。導入順を板単体→2板→原本変更なしの配置へ修正。旧rev34帯状面/旧rev35眼・皮膚支持・合わせ込み案は不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存眼部・顔を維持し独立第4支持パーツを作らない。
- P0/P1/P2 CPU方式検証済み。P3原画寸法差許容・自然さ優先、完全一致/IoUは合格条件でなく2%比較目標のみ。今回まぶたUVを先細り単一Bezier線へ変更。独立板各30v/20quad、まつ毛候補・肌分離診断を記録式から再現（前回バイト一致未証明、今回A/B同一）。まぶたα成分2→1、穴0、正面/右/45°可視806/404/850px、深度不足0、まつ毛深度不足0。A/Bまぶた可視範囲外差0、元肌深度一致。原本/保存/参考/原画SHA不変。
- P3/R00未合格。孤立三角片解消。肌補完跡・側面自然さ残存。次は検証済みUVマスク内の肌RGB補完のみを別診断コピーで改善、両板形状/配置/UV/仮描画・原本維持。正式Blender/GPU/フィルタ/動作未検証、R01/Muse/工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回復元コード・rev33容量/SHA完全一致、原本/参考/正面・右原画SHA一致、変更なし。毎回実体照合。rev33不在時はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpoint復元、参考不在時はfull_redesign.reference_accessを適用。参考ライブラリID libfile_e2072965895c8191b0d965286e274e19、現添付 file_000000009f748206be4463f07aeb5939。別チャットライブラリ取得未実証。
- 正式BLEND、67骨/保護属性/元画像/アクション・原本外形・固定登録維持。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- P3比較 r00_comparison.png 588390 bytes SHA-256 3ff8443a2216cf58645c8f380cbb11e46d0ea78aab633b75df78a9432fac3fa3、ローカル/チャット。Dropbox旧固定/一時比較保持、安全上書き不可。詳細design.json r00_layout_result。固定ローカル復元コード/p3_lid.py保存、環境切替残存未証明。今回復元コード可逆圧縮転送で20418 bytes/SHA一回一致、rev33完全復元。
