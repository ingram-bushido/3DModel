# 3DModel — 現在の引き継ぎ

## 現況（2026-12-10 JST）
- 工程00固定登録維持。STAGE01-EYES-001 revision36 / R-EYE-RESET-R00-P1。保存GLB実体rev33。R00/工程01未合格。導入順を板単体→2板→原本変更なしの配置へ修正。旧rev34帯状面/旧rev35眼・皮膚支持・合わせ込み案は不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存眼部・顔を維持し独立第4支持パーツを作らない。
- P0まつ毛MASK単体のCPU方式検証完了。6×5格子30v/20quad、GLB40tri、512²RGBA仮図柄。無地/実枠・内部辺/同一板の透過描画を正面/45/側面で確認。UV縮退/反転・非多様体辺0、板外描画0px、保存再読込で座標/UV/索引/RGBA一致。顔/眼部/原画の形状合わせ込みなし、原本変更なし。正式Blender/GPU/動作は未検証。
- 次はP1まぶたBLEND板1枚の単体検証のみ。P2二板だけの前後・透過順→P3原本を変更しない配置/原画比較。各成立後に次へ。P0〜P2に対象の顔/眼球/皮膚支持作成・配置/合わせ込み禁止。原本変更の必要性はP3以降の実証後に別途審査。R01/Muse正式造形・工程02以降禁止。AGENTS.md最優先導入ゲート、design.json incremental_checkpoint.full_redesign.introduction_gate。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回3実体の作業前後SHA一致、変更なし。毎回実体照合。rev33不在時はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpoint復元、参考不在時はfull_redesign.reference_accessを適用。参考ライブラリID libfile_e2072965895c8191b0d965286e274e19、現添付 file_000000009f748206be4463f07aeb5939。別チャットライブラリ取得未実証。
- 正式BLEND、67骨/保護属性/元画像/アクション・原本外形・固定登録維持。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- P0比較 r00_comparison.png 35762 bytes SHA-256 422fc1f7e9bc6d0ec33c4943938c7d83f02f56148e0fcdf62e8bdbdae1ec563b、ローカル/チャット保存。独立試験GLB6044 bytesは一時領域のみ。Dropbox旧固定/一時比較保持、安全上書き不可で今回リモート画像未更新、別名追加禁止。設計・検証詳細は既存design.json r00_layout_result、過去はGit履歴。
