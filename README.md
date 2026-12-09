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
- ユーザー確認済み参考方式：独立不透明眼部、広い透過まつ毛/まぶた、顔支持構造。原画寸法差許容、原本頬/非対象顔保護、参考データ流用禁止。眼169v/308tri・支持380v/580triはdesign.json reference_style_reset.closed_carrier_contact/sparse_return_trialから復元。静的接触1閉ループ・開放端0、4方向各252/252点外周遮蔽。
- 旧正式rev18開口は現候補より4方向全400/400点前方。代替実接触20点との差4.57～8.40mm、旧投影内保護身体1367画素。旧形状・役割未変更、正式統合未成立（rim_reconciliation）。
- 最新：原画虹彩・白目の手動トレースと5倍CPU診断。側面虹彩6550中5268不可視（曲面投影なし2964/遮蔽2304）、白目8728中2606不可視（416/2190）。同一表面の両方向色指定競合あり。形状固定の一体描画調整で虹彩IoU正面91.10→91.55%、側面2.01→2.37%に留まり非採用。前回仮描画RGB SHA再生成一致。全頭部4方向で深度差/眼部外描画差/頬差分0。詳細design.json iris_balance_diagnostic。画像2枚一時保存。正式モデル/Dropbox無変更。
- 再開：眼部全体の奥行き・湾曲と白目虹彩の投影を一体設計し、自然さ・閉接触/外周隠れ・原本全頭部保護を再検証。テクスチャ単独や個別頂点微調整反復禁止。正式開口の仕様整合未解決、無断切替禁止。正式GUI・接触/共面・溶接/四角面化・UV/リグ動作・UE5・既存閉塞面4交差ペア未解決。履歴はGitのみ。
