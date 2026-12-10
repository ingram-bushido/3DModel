# 3DModel — 現在の引き継ぎ

## 現況（2026-12-10 JST）
- 工程00固定登録維持。STAGE01-EYES-001 revision36 / R-EYE-RESET-R00-P3。保存GLB実体rev33。R00/工程01未合格。導入順を板単体→2板→原本変更なしの配置へ修正。旧rev34帯状面/旧rev35眼・皮膚支持・合わせ込み案は不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存眼部・顔を維持し独立第4支持パーツを作らない。
- P0/P1/P2 CPU方式検証済み。原画寸法差許容・自然さ優先。P3目尻の限定A/B、側面隙間中央値2→0px、眼部遮蔽378→542/4036、正面不変、深度不足/影響外差0。ただし鋭い目尻を損ない白目遮蔽増加、B不採用。前回A・固定板/UV/まぶた/調和肌維持。CPU静止の独立板方式成立性確認、局所静止修正反復終了。正式視覚品質/肌/動作は未合格・未検証。
- P3/R00未合格。次は実原本の眼部モーフ/ウェイト/アニメーション入力との固定A板の変形互換性調査、実データで可能な診断試験のみ。静止交差0は動作保証でない。現環境Blender実行ファイル/bpyなし、正式GPU/動作未検証。原本編集/第4部品/R01/Muse・工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回はrev33/前回コード残存、3GLB/正面・右原画SHA一致、復元不要、変更なし。毎回実体照合。rev33不在時はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpoint復元、参考不在時はfull_redesign.reference_accessを適用。参考ライブラリID libfile_e2072965895c8191b0d965286e274e19、現添付 file_000000009f748206be4463f07aeb5939。別チャットライブラリ取得未実証。
- 正式BLEND、67骨/保護属性/元画像/アクション・原本外形・固定登録維持。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- P3比較 r00_comparison.png 705351 bytes SHA-256 c5be041540fa0d15cdbdb0549851aa2d093229ced108c4e77a68af79ba2ab01b、ローカル/チャット。A維持/B不採用。Dropbox旧固定/一時比較保持、安全上書き不可。詳細design.json r00_layout_result。p3_corner.pyローカル保存、環境切替残存未証明。
