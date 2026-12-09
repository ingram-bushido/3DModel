# 3DModel — 現在の引き継ぎ

## 現況（2026-12-09 JST）
- 工程00固定登録維持。右目正式上縁rev13・下縁rev17・閉ループrev18部分合格。工程01未合格、02以降禁止。
- STAGE01-EYES-001 revision33 / R-EYE-REF-TARGET-CARRIER-001 / GPT_PROTOTYPE_INCOMPLETE。参考方式。原画間の目サイズ差は完全一致を強制せず違和感ない立体形状優先、残差明記。他の品質条件維持。参考方式はユーザー確認済み、対象固有形状は調整中。正式BLEND不変、Muse新指示なし。

## 最新実体・復元
- Dropbox /3DModel/character.glb 117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。/3DModel/comparison.png 549512 bytes / SHA-256 9ebd3f1417591926f6cab1c1059e557590f152c6fa4371b316113707af396dbf。変更なし、直接再取得未実施。
- 毎回GLB実体/SHA確認。残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointの非公開UTF-8コード20,418 bytesを取得/原本・原画・コードSHA照合/実行/出力SHA照合。今回復元済みGLBを前後照合、原本/原画/参考/復元GLB前後SHA一致。
- 原本original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。身体primitive0・非対象顔・67骨/逆バインド・元画像/アクション保護。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。muse-work rev20 BLEND LFS 76b8d0fe104ea48772b63b78055a840ad378ba6e36d00c3125db4502b674d027、採用未判定。

## 最新設計
- ユーザー確認済み参考方式：独立不透明眼部、広い独立透過まつ毛/まぶた、顔支持構造。対象固有眼部141v/252triはdesign.json incremental_checkpoint.reference_style_reset.target_specific_carrierの式/係数で復元可能。原画間寸法差は許容。実形状/画像等参考直接流用禁止。
- 最新ユーザー指示：部分修正反復で頬との乖離・顔曲面崩壊を生じさせない。原本皮膚69 p0..4/反対眼を固定し単一アフィン眼部調整。正面不足4688→4337、側面7880→7936、外周遮蔽不足14→4、局所交差306→325、保護身体0。側面微退行・接続未解決につき試験形状非採用、前回基準面維持。全頭部4方向CPU比較で皮膚変位0mm/変更面0、眼部外接範囲+1mm外の変化0、原画行480以降原本との差0。
- 参考眼/顔の交差147ペア、正規化3断面で上下接触2/2/2、対象1/1/2。下側内部支持関係が未成立。交差数単独で合否判定しない。詳細task.md/design.jsonのwhole_eye_protection_trial。比較2枚チャット提示、一時保存。正式モデル/Dropbox無変更。
- 再開：前回対象曲面から、参考の内側折返し支持構造の原理を用い下側内部支持を一続きの面として設計。頬・外側皮膚・正式rev18保護。個別頂点微調整・全面置換反復禁止。各単位で原本全頭部4方向・保護実データ照合。正式GUI・共面/接続・溶接/四角面化・UV/リグ動作・UE5・既存閉塞面4交差ペア未解決。履歴はGitのみ。
