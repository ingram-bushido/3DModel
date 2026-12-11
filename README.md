# 3DModel — 現在の引き継ぎ

## 現況（2026-12-11 JST）
- 工程00固定登録維持。STAGE01-EYES-001 revision36 / R-EYE-RESET-R00-P3。保存GLB実体rev33。R00/工程01未合格。導入順を板単体→2板→原本変更なしの配置へ修正。旧rev34帯状面/旧rev35眼・皮膚支持・合わせ込み案は不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存眼部・顔を維持し独立第4支持パーツを作らない。
- P0/P1/P2 CPU方式検証済み、P3静止独立板方式成立性確認・現行A維持。閉眼診断は3方向可視0でも目頭自己交差69で不採用（Git 3b1f4722fced8614af8af84301b78fd1e7cb85fb）、別作業として保留。
- 参考眼部実体再確認：右401単一非球面145v/252tri、画像57白目+虹彩一体α全255、AL/eye虹彩/瞳孔/反射等別画像49〜55、単独眼骨399、モーフ0。独立円盤合わせ込みB/C/D/E不採用。Unity実動作未再現。参考直接流用禁止。
- まつ毛差戻し指摘：焼込表示は分離診断で正式モデル変更なし、統合比較として不適切。保持A独立両板を再現、板配列SHA一致、RGBAバイト一致未証明（履歴SHA維持）、肌補完数/両α数/3方向可視数・眼部遮蔽数は前回一致。今後統合比較に現行独立両板を維持、単品分離は明記し統合も示す。
- P3/R00未合格。次は既存白目基面で白目+非円形虹彩の一体描画1案、独立虹彩だけ診断表示から除外、両板/顔/肌/原本保持。基面変更は具体的欠陥が判明した場合のみ別単位。原本視線交差・閉眼69自己交差保留。正式Blender/GPU/動作未検証、R01/Muse・工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回はrev33/前回コード残存、3GLB/正面・右原画SHA一致、復元不要、変更なし。毎回実体照合。rev33不在時はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpoint復元、参考不在時はfull_redesign.reference_accessを適用。参考ライブラリID libfile_e2072965895c8191b0d965286e274e19、現添付 file_000000009f748206be4463f07aeb5939。別チャットライブラリ取得未実証。
- 正式BLEND、67骨/保護属性/元画像/アクション・原本外形・固定登録維持。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- P3比較 r00_comparison.png 365323 bytes SHA-256 bfe0b20e1bd2e5fae6bece5773a27e0ad9057dacfe4adfba6100089279a5a70b、ローカル/チャット。詳細design.json r00_layout_result。固定ローカルp3_reference_eye_audit.py/p3_board_reconstruct.py/p3_restore_view.py。Dropbox旧固定/一時比較保全、安全上書き不可。環境切替残存未証明。
