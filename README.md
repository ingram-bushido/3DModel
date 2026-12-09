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
- ユーザー確認済み参考方式：独立不透明眼部、広い透過まつ毛/まぶた、顔支持構造。原画寸法差許容、頬/非対象顔保護、参考実データ流用禁止。眼169v/308tri・支持380v/580triはdesign.json reference_style_reset.closed_carrier_contact/sparse_return_trialから復元。静的接触1閉ループ、外周4方向各252/252遮蔽。
- 旧正式rev18開口は現候補より4方向全400/400点前方、代替実接触20点との差4.57～8.40mm。旧形状/役割未変更、正式統合未成立（rim_reconciliation）。
- 最新：周回8内のC2三次Bスプライン26基底で共通変形、法線変化5°以内/最大2mmの保守的試験条件。LP平均虹彩前進0.158mm、皮膚最大0.121mm、法線最大2.27°、隣接角増分1.51°、保護共有30点固定。眼IoU正面68.21→68.22%/側面33.51→33.73%、虹彩91.08→91.11%/2.01→2.35%。側面改善不足で非採用。閉接触1、外周全遮蔽、保護身体交差0、頬差分0。独立再現SHA一致。詳細design.json normal_bounded_support、画像一時保存。正式モデル/Dropbox無変更。
- 再開：継承曲面・皮膚の変形反復を終了。旧正式rev18開口の仕様整合未解決、無断廃止/切替禁止。隔離設計では実開口・支持面の接続構造から対象固有の一体構成を再検討。頬/非対象外面保護、全頭部比較。正式GUI・接触/共面/自己交差・溶接/四角面化・UV/リグ動作・UE5・既存閉塞面4交差ペア未解決。履歴はGitのみ。
