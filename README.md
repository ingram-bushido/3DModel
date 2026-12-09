# 3DModel — 現在の引き継ぎ

## 現況（2026-12-09 JST）
- 工程00固定登録維持。右目正式上縁rev13・下縁rev17・閉ループrev18部分合格。工程01未合格、02以降禁止。
- STAGE01-EYES-001 revision33 / R-EYE-REF-TARGET-CARRIER-001 / GPT_PROTOTYPE_INCOMPLETE。参考方式。原画間の目サイズ差は完全一致を強制せず違和感ない立体形状優先、残差明記。他の品質条件維持。参考方式はユーザー確認済み、原本皮膚ベースの静的接触閉ループ成立、正式開口統合未成立。正式BLEND不変、Muse新指示なし。

## 最新実体・復元
- Dropbox /3DModel/character.glb 117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。/3DModel/comparison.png 549512 bytes / SHA-256 9ebd3f1417591926f6cab1c1059e557590f152c6fa4371b316113707af396dbf。変更なし、直接再取得未実施。
- 毎回GLB実体/SHA確認。残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointの非公開UTF-8コード20,418 bytesを取得/原本・原画・コードSHA照合/実行/出力SHA照合。今回復元済みGLBを前後照合、原本/原画/参考/復元GLB前後SHA一致。
- 原本original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。身体primitive0・非対象顔・67骨/逆バインド・元画像/アクション保護。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。muse-work rev20 BLEND LFS 76b8d0fe104ea48772b63b78055a840ad378ba6e36d00c3125db4502b674d027、採用未判定。

## 最新設計
- ユーザー確認済み参考方式：独立不透明眼部、広い透過まつ毛/まぶた、顔支持構造。原画寸法差許容、原本頬/外側皮膚保護、参考データ流用禁止。対象眼141v/252tri・内部折返し380v/580triはdesign.jsonのtarget_specific_carrier/sparse_return_trialから復元。
- 正式rev18 20点×20サンプルの実深度検査：原本皮膚+眼+支持面より4方向全400/400点が前方（0.1mm超）。正式点を直接つなぐ外面突出を避ける。正式形状・役割無変更、統合未成立。
- 全周の接触交線353セグメント・開放端2は眼外周に存在。同じ解析曲面r=1.05の一周を追加し169v/308tri、既存141v/252tri不変、非多様体0、保護身体/自己非共面交差0、最大面間法線角4.87°。370セグメントの単一閉ループ・開放端0、周縁4方向各252/252点遮蔽、新規可視24/4/22/0画素（5倍）、既存可視損失0。全頭部4方向で頬・眼外接+1mm外差分0。再現SHA一致。詳細design.json reference_style_reset.closed_carrier_contact、画像一時保存。静的設計候補、正式採用なし。
- 再開：正式20点と参考方式の仕様整合が未確定。無断変更・外面への橋渡し・同じ微調整反復禁止。原本支持の閉ループ候補を維持し、正式統合解決後にまぶた/まつ毛を逐次検証。正式GUI・共面/接触・溶接/四角面化・UV/リグ動作・UE5・既存閉塞面4交差ペア未解決。採用モデル/BLEND/Dropbox無変更。履歴はGitのみ。
