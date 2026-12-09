# 3DModel — 現在の引き継ぎ

## 現況（2026-12-10 JST）
- 工程00固定登録維持。STAGE01-EYES-001 revision36 / R-EYE-RESET-R00-P3。保存GLB実体rev33。R00/工程01未合格。導入順を板単体→2板→原本変更なしの配置へ修正。旧rev34帯状面/旧rev35眼・皮膚支持・合わせ込み案は不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存眼部・顔を維持し独立第4支持パーツを作らない。
- P0/P1単体とP2二板のCPU方式検証完了。P2各30v/20quadを保持、2ノード/2メッシュ/2材質、GLB再読込座標/UV/索引/RGBA一致。板の全体前後配置2条件で全1600三角面組検査、各200投影重複（線/点96含む）、3D交差0。正面遮蔽/半透明合成1392/1392px、45°752/814px。6試験の合成誤差・板外描画・完全透明背景差0。側面は板重複のみで図柄相互重複なし。正式Blender/GPU/動作未検証。
- 次はP3原本未編集の別環境配置/原画比較。ここで初めて対象合わせ込みの検証を許可。既存顔/眼/皮膚を維持、新眼基面・第4支持面・原本変更禁止。板だけで解決できない具体的欠陥の実証後のみ別作業を審査。R00全体未合格、R01/Muse正式造形・工程02以降禁止。AGENTS.md最優先導入ゲート、design.json incremental_checkpoint.full_redesign.introduction_gate。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回3実体の作業前後SHA一致、変更なし。毎回実体照合。rev33不在時はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpoint復元、参考不在時はfull_redesign.reference_accessを適用。参考ライブラリID libfile_e2072965895c8191b0d965286e274e19、現添付 file_000000009f748206be4463f07aeb5939。別チャットライブラリ取得未実証。
- 正式BLEND、67骨/保護属性/元画像/アクション・原本外形・固定登録維持。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- P2比較 r00_comparison.png 86192 bytes SHA-256 8bb5f2f513c059626461e5900fd0bce52db910a0587085c209734369b113073b、ローカル/チャット。独立試験GLB27272 bytesは一時領域のみ。Dropbox旧固定/一時比較保持、安全上書き不可、別名追加禁止。詳細design.json r00_layout_result、P1はGit b477c70ad579f6df6b2ac3378dbdd1a717f8f674、P0はGit 79e498a6d9d17e52f0c51bfe465e2b49986dec92。
