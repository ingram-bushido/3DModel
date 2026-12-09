# GPT直接作業（固定パス）
- task_id: STAGE01-EYES-001
- revision: 36（導入ゲートの変更。保存GLB実体rev33）
- subtask: R-EYE-RESET-R00-P2 / 独立二板の透過・前後関係検証
- 状態: GPT_R00_P0_P1_CPU_DIAGNOSTIC_VERIFIED_P2_PENDING
- 更新: 2026-12-10 JST

## 正本・保護
- AGENTS.md最優先「板単体の方式成立を先行する導入ゲート」、design.json incremental_checkpoint.full_redesign.introduction_gate/sheet_contract を適用。旧rev34帯/旧rev35眼・皮膚支持・対象合わせ込み案は履歴に保全し不採用（Git b396bc5592ead59018535c604424518d7666d199）。既存顔/眼部/皮膚を維持、独立第4支持面を作らない。原本・非対象面・67骨・全保護属性・固定登録・元画像/アクション・正式BLEND保護。
- 毎回 rev33 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281 を照合。rev33不在なら指定非公開復元、参考不在ならreference_accessの指定取得。今回3実体は前後SHA一致。参考の別チャットライブラリ取得未実証。

## 導入の固定順序
- P0 独立まつ毛板1枚 MASK → P1 独立まぶた板1枚 BLEND → P2 独立2板のみの透過/前後関係 → P3 原本を変更しない別環境での配置・原画比較。各段階の成立を審査してから次へ。P0〜P2では顔/眼球/支持面の作成・配置、原画への合わせ込み、皮膚との干渉調整は禁止。P3でも既存モデルは編集しない。変更の必要性が実証された場合のみ別単位の最小変更を審査。正式GUI/工程01/品質条件維持。
- P0 MASK単体はCPU方式検証済み（Git 79e498a6d9d17e52f0c51bfe465e2b49986dec92 の design.json r00_layout_result）。今回P1 BLEND単体を検証。単位なし6×5格子30v/20quad、GLB40tri、512²RGBA独自仮図柄とα64/128/255確認パッチ。同一面の無地/実外周・内部辺/BLENDを正面/45/側面比較。UV縮退/反転・非多様体辺0、板外描画/完全透明部背景差0px、全視点の線形光合成計算誤差0、GLB再読込で座標/UV/索引/RGBA一致。側面は複数面ヒット2587px、画素単位深度整列で検証（実エンジン整列の証明ではない）。側面の単一ヒットα128/255サンプルなし。P1 CPU前提成立。正式Blender/GPU・動作未検証、R00未合格。
- 現行単一作業P2。P0/P1の独立板二枚だけで、実際の重なり/前後関係、MASK遮蔽とBLEND合成順、正面/斜め/側面、無地/枠/透過、保存再読込を確認。既存実体の形状・原画への合わせ込み、顔/眼/皮膚の追加や変更禁止。P2未成立ならP3へ進まない。R01/Muse正式造形・工程02以降禁止。

## 保存
- P1比較 r00_comparison.png 63538 bytes SHA-256 cb3b7507d429790779aa2e4f057cbb3d8ce55028df0ffcd634361f9ed751240b はローカル/チャット。独立試験GLB 21472 bytes は一時領域のみ。P0試験GLBも一時領域、必要時は旧Git設計記録から復元。Dropbox旧固定/一時比較保全、安全上書き不可、別名追加禁止。詳細design.json incremental_checkpoint.full_redesign.r00_layout_result。
