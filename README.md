# 3DModel — 現在の引き継ぎ

## 現況（2026-12-10 JST）
- 工程00固定登録維持。STAGE01-EYES-001 revision36 / R-EYE-RESET-R00-P3。保存GLB実体rev33。R00/工程01未合格。導入順を板単体→2板→原本変更なしの配置へ修正。旧rev34帯状面/旧rev35眼・皮膚支持・合わせ込み案は不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存眼部・顔を維持し独立第4支持パーツを作らない。
- P0/P1/P2 CPU方式検証済み。P3静止配置・既存描画分離の成立はGit 9b8d01c648fb2d0bced84084aba3a19c3c6dacb5 とその履歴。今回環境切替で一時試験データ不在、復元コード転記差分を行90/91に特定・修復し20418 bytes/SHA完全一致、rev33完全復元。記録式からまつ毛板30v/20quad再構成、旧試験バイト一致未証明。近似原画マスクの投影診断で正面由来αの右IoU45.93%、共通αの被覆正面67.02%/右59.90%。共通α不採用、統合描画/遮蔽未検証、原本/眼/皮膚変更なし。
- P3/R00未合格。独立板の全体曲率とUV描画の整合を限定検証、前回分離肌の診断再現、全顔・側面・斜め・遮蔽を評価。形状変更を前提としない。正式Blender/GPU/フィルタ/動作未検証、R01/Muse/工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回復元コード・rev33容量/SHA完全一致、原本/参考/正面・右原画SHA一致、変更なし。毎回実体照合。rev33不在時はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpoint復元、参考不在時はfull_redesign.reference_accessを適用。参考ライブラリID libfile_e2072965895c8191b0d965286e274e19、現添付 file_000000009f748206be4463f07aeb5939。別チャットライブラリ取得未実証。
- 正式BLEND、67骨/保護属性/元画像/アクション・原本外形・固定登録維持。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- P3比較 r00_comparison.png 315021 bytes SHA-256 8a70d14dcb4f1d310d84279f8ae6833ea658001d4fc144e4829a79bffd64515e、ローカル/チャット。Dropbox旧固定/一時比較保持、安全上書き不可、別名追加禁止。詳細design.json r00_layout_result、復元差分修復は storage.automatic_handoff.checkpoint.transfer_repair。
