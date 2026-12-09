# 3DModel — 現在の引き継ぎ

## 現況（2026-12-09 JST）
- 工程00固定登録維持。工程01眼部をユーザー指示で全再設計。task STAGE01-EYES-001 revision34 / R-EYE-RESET-R00。設計指示のrevisionで、保存GLB実体はrev33。工程01未合格、02以降禁止。
- 旧rev13/17/18部分合格・rev33実体を保全するが新設計の開口/曲面を拘束しない。旧試験記録はGit d8fc95bd14ec839e59986adb2e302172a681dddf。AGENTS.md/working/task.md/working/design.jsonを全再設計仕様に置換更新。旧試験の反復を終了。
- 原本を基礎に参考方式の非球面独立眼部、局所支持/開口、広い独立透過まぶた/まつ毛を新規構築。原画寸法差許容・自然さ優先、残差明記。頬/鼻/こめかみ・非対象皮膚・身体primitive0・身体側接続・保護属性・67骨/逆バインド・元画像/アクション維持。参考の実データ直接流用禁止。

## 最新実体・復元
- Dropbox /3DModel/character.glb 117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。/3DModel/comparison.png 549512 bytes / SHA-256 9ebd3f1417591926f6cab1c1059e557590f152c6fa4371b316113707af396dbf。固定実体変更なし、直接再取得なし。
- 毎回GLB実体/SHA確認。残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointの非公開UTF-8コード20418 bytesを取得/原本・原画・コードSHA照合/実行/出力SHA照合。今回実体・原本・参考・正面右側面原画SHA一致。
- 原本original/model.glb SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。参考SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- 旧正式rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。正式BLEND未変更。旧開口を新規設計の固定条件から外しただけで旧実体は無変更。

## 新設計・再開
- R00原本/参考の実データ測定・設計基準図完成。原本眼部物理寸法30.70/22.04/14.98mm、原画可視寸法概算 正面20.83×11.54mm/側面6.70×12.34mm。原本周回9は局所調査上限（全域編集許可ではない）。詳細design.json incremental_checkpoint.full_redesign。
- 次はR00の新しい全体配置（眼部/支持/広い透過面/仮描画、正面側面斜め・全顔、実遮蔽/接触/保護の成立性確認）。旧曲面最適化を繰り返さない。正式制作・採用ではない。
- R01原本準備→R02眼基面→R03支持/開口→R04一体UV/描画→R05まぶた→R06まつ毛→R07右眼統合→R08反対眼→R09工程01審査。GPT設計・独立検証、Muse正式GUI、逐次審査/固定パス/全顔比較を維持。現GPT環境Blenderなし、正式造形未実施。工程01未合格。
