# GPT直接作業（固定パス）
- task_id: STAGE01-EYES-001
- revision: 36（導入ゲートの変更。保存GLB実体rev33）
- subtask: R-EYE-RESET-R00-P3 / 原本を変更しない独立板の配置検証
- 状態: GPT_R00_P3_FIXED_LASH_BOARD_PROJECTION_NOT_PASSED
- 更新: 2026-12-10 JST

## 正本・保護
- AGENTS.md最優先「板単体の方式成立を先行する導入ゲート」、design.json incremental_checkpoint.full_redesign.introduction_gate/sheet_contract を適用。旧rev34帯/旧rev35眼・皮膚支持・対象合わせ込み案は履歴に保全し不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存顔/眼部/皮膚を維持、独立第4支持面を作らない。原本・非対象面・67骨・全保護属性・固定登録・元画像/アクション・正式BLEND保護。
- 毎回 rev33 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281 を照合。rev33不在なら指定非公開復元、参考不在ならreference_accessの指定取得。今回rev33不在→非公開コード転記差分を行90/91に特定・修復、コード20418 bytes/SHA一致→rev33完全復元。原本/参考/正面・右原画SHA一致。参考の別チャットライブラリ取得未実証。

## 導入の固定順序
- P0 独立まつ毛板1枚 MASK → P1 独立まぶた板1枚 BLEND → P2 独立2板のみの透過/前後関係 → P3 原本を変更しない別環境での配置・原画比較。各段階の成立を審査してから次へ。P0〜P2では顔/眼球/支持面の作成・配置、原画への合わせ込み、皮膚との干渉調整は禁止。P3でも既存モデルは編集しない。変更の必要性が実証された場合のみ別単位の最小変更を審査。正式GUI/工程01/品質条件維持。
- P0/P1/P2 CPU方式検証済み。P3静止配置交差0・既存描画のテクスチャ分離成立はGit 9b8d01c648fb2d0bced84084aba3a19c3c6dacb5 とその履歴。今回一時スクリプト・試験GLB残存なし、記録式からまつ毛板30v/20quadを再構成（旧試験バイト一致は未証明）。固定板の正面/右原画の暗色マスクをUVへ写し投影比較。正面由来αの右IoU45.93%、両面共通αは正面67.02%/右59.90%の原画マスク被覆に留まる。近似色閾値マスク、全投影面の和、遮蔽/統合レンダーなし。今回原本/眼/皮膚変更なし。
- P3未合格。共通αを採用しない。板全体の曲率・UV描画の整合を限定的に検証し、原本形状を変更せず前回の分離肌画像を診断内で再現した上で全顔・側面・斜め・遮蔽を評価。正式Blender/GPU/動作未検証。R01/Muse正式造形・工程02以降禁止。

## 保存
- P3比較 r00_comparison.png 315021 bytes SHA-256 8a70d14dcb4f1d310d84279f8ae6833ea658001d4fc144e4829a79bffd64515e、ローカル/チャット。Dropbox旧固定/一時比較保全、安全上書き不可。詳細design.json incremental_checkpoint.full_redesign.r00_layout_result。復元差分修復手順は storage.automatic_handoff.checkpoint.transfer_repair。正式モデル変更なし。
