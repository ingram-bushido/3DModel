# GPT直接作業（固定パス）
- task_id: STAGE01-EYES-001
- revision: 36（導入ゲートの変更。保存GLB実体rev33）
- subtask: R-EYE-RESET-R00-P1 / 独立まぶた板の単体BLEND透過検証
- 状態: GPT_R00_P0_CPU_DIAGNOSTIC_VERIFIED_P1_PENDING
- 更新: 2026-12-10 JST

## 正本・保護
- AGENTS.md最優先「板単体の方式成立を先行する導入ゲート」、design.json incremental_checkpoint.full_redesign.introduction_gate/sheet_contract を適用。旧rev34帯/旧rev35眼・皮膚支持・対象合わせ込み案は履歴に保全し不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存顔/眼部/皮膚を維持、独立第4支持面を作らない。原本・非対象面・67骨・全保護属性・固定登録・元画像/アクション・正式BLEND保護。
- 毎回 rev33 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281 を照合。rev33不在なら指定非公開復元、参考不在ならreference_accessの指定取得。今回3実体は前後SHA一致。参考の別チャットライブラリ取得未実証。

## 導入の固定順序
- P0 独立まつ毛板1枚 MASK → P1 独立まぶた板1枚 BLEND → P2 独立2板のみの透過/前後関係 → P3 原本を変更しない別環境での配置・原画比較。各段階の成立を審査してから次へ。P0〜P2では顔/眼球/支持面の作成・配置、原画への合わせ込み、皮膚との干渉調整は禁止。P3でも既存モデルは編集しない。変更の必要性が実証された場合のみ別単位の最小変更を審査。正式GUI/工程01/品質条件維持。
- 今回 P0 CPU方式検証実施。単位なし座標6×5格子30頂点/20四角面、試験GLB40tri、512²RGBAの独自仮図柄、MASK .5。同じ面を無地/実外周・内部辺/透過有効で正面/45/側面比較。UV縮退・向き反転・非多様体辺0、全3視点で透明部と不透明部描画、板外描画0px。独立GLB保存/再読込で座標/UV/インデックス/RGBA完全一致。原本・rev33・参考無変更。正式Blender/GPU描画・動作未検証、R00未合格。
- 現行単一作業 P1。顔・眼部・原画との照合を行わない独立板1枚のBLEND検証。少数四角面、同一メッシュの無地/外周/内部辺/透過表示、UV・中間αの合成・保存再読込。P1未成立ならP2に進まない。P3/R01/Muse正式造形・工程02禁止。

## 保存
- P0比較 r00_comparison.png 35762 bytes SHA-256 422fc1f7e9bc6d0ec33c4943938c7d83f02f56148e0fcdf62e8bdbdae1ec563b はローカル/チャット。試験用GLB 6044 bytes は一時領域のみ、正式モデルではない。Dropbox旧固定・既存一時比較保全、安全上書き不可、別名追加禁止。詳細はdesign.json incremental_checkpoint.full_redesign.r00_layout_result。
