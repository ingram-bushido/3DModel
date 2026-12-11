# 3DModel — 現在の引き継ぎ

## 現況（2026-12-11 JST）
- 工程00固定登録維持。STAGE01-EYES-001 revision36 / R-EYE-RESET-R00-P3。保存GLB実体rev33。R00/工程01未合格。導入順を板単体→2板→原本変更なしの配置へ修正。旧rev34帯状面/旧rev35眼・皮膚支持・合わせ込み案は不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存眼部・顔を維持し独立第4支持パーツを作らない。
- P0/P1/P2 CPU方式検証済み、P3静止独立板方式成立性確認・現行A維持。閉眼診断は3方向可視0でも目頭自己交差69で不採用（Git 3b1f4722fced8614af8af84301b78fd1e7cb85fb）、別作業として保留。
- 虹彩の指摘を受け実試作。原画の非円形可視輪郭/青色模様からB（固定虹彩面のα描画）・C（右虹彩物理非円形、元幅14.64mm維持、縦13.88→15.18mm）を比較。3方向＋4実視線モーフweight1正面CPU、原本焼込まつ毛使用、独立板非表示。Bは正面可視10735→8263px縮小・補完跡、Cは白目面6/皮膚192交差、双方未採用。原本/顔/白目/開口変更なし。可視和以外差0。
- P3/R00未合格。次はCの交差箇所/既存眼部許容域から一貫した虹彩輪郭1案を検証、局所反復・真円/完全一致強制・顔/開口/白目編集禁止。その後に独立した描画仕上げと保留閉眼設計。正式Blender/GPU/反対眼/連続複合動作未検証、R01/Muse・工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回は環境切替でrev33不在→正本コード20418 bytes/SHA一致、rev33完全復元。3GLB/正面・右原画SHA一致、変更なし。毎回実体照合。rev33不在時はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpoint復元、参考不在時はfull_redesign.reference_accessを適用。参考ライブラリID libfile_e2072965895c8191b0d965286e274e19、現添付 file_000000009f748206be4463f07aeb5939。別チャットライブラリ取得未実証。
- 正式BLEND、67骨/保護属性/元画像/アクション・原本外形・固定登録維持。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- P3比較 r00_comparison.png 848686 bytes SHA-256 eb59078929f54aa9e8997e9458664e01a27d89e6210b8899b097d937ad0c1971、ローカル/チャット。iris_trial.pngはC用未採用UV試作。詳細design.json r00_layout_result。固定ローカルiris_base.py/p3_iris.py/p3_iris_shape.py、復元コード・rev33 SHA完全一致。Dropbox旧固定/一時比較保全、安全上書き不可。環境切替残存未証明。
