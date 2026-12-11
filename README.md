# 3DModel — 現在の引き継ぎ

## 現況（2026-12-11 JST）
- STAGE01-EYES-001 revision36 / R00-P3、保存GLB rev33。P0/P1/P2 CPU方式検証済み、R00/工程01未合格。参考GLBは手法のみ、原画に十分近づけ外観を大きく変えない。100%一致不要。ユーザー赤まつ毛/青眼部注記はdesign.json r00_layout_result.user_visual_guideの非公開実画像を参照。側面白目とまつ毛の位置関係未解決。
- **前回、直前の試作C＋E2を外観再構成済み。今回は実体取得未達、形状のみ部分復元。** rev33は旧保存モデルで代替禁止。C眼部153v/128quad＋既存顔接続、E2独立まつ毛30v/20quad、Dまぶた35v/24quad、楕円一体描画。旧実比較に対する実CPU RGB一致正面102789/102816、側面102812/102816（99.974%/99.996%）、側面まつ毛4748px一致。新配列2回実行SHA一致。外観再現であり正式採用・旧バイト一致ではない。
- コンパクト実試作チェックポイント ce2_checkpoint.zip 187352 bytes SHA-256 e2343df9169d75fc75c20f405e6c5d96f86f86428c79ab41cdb50755a7ab2a1f を非公開ページへ保存、アップロードSHA/掲載確認。実頂点/面/四角面/RGBA NPZ・実行コード・検証値を収録。取得参照・構成・全SHA・再開手順はdesign.json incremental_checkpoint.full_redesign.r00_layout_result.last_visual_trial.checkpoint。独立raw再取得・別チャット取得未実証。正式GLBではない。取得失敗時も旧rev33や無効Gに差戻さない。
- 今回、非公開ZIPの読取は形式非対応、raw取得は不可視エラー。前回実比較とユーザー注記のサイズ/SHAは参照応答と一致するが画素未取得。ZIP/NPZ/試作コードの実バイト未照合。記録式に基づく形状部分復元：C153v/128quad、E2 30v/20quad、D35v/24quad、外側270頂点不変、C面積比/法線反転数一致。実メッシュ枠をPython表示。部分配列/コードはローカルのみ、正式変更なし。詳細はdesign.json last_visual_trial.current_handoff。次は実体・コード・旧比較・ユーザー注記の取得と外観照合から、ユーザー実注記・原画の固定投影比較で側面の白目/まつ毛の関係を修正。参考直接流用・生成線画・完全一致強制・局所反復・第4部品禁止。実比較画像直接表示。正式面品質/閉眼/視線/反対眼/Blender/GPU/連続動作未合格・未検証、R01/Muse・工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。現環境でrev33・原本・参考GLB・4原画・旧復元コードSHA一致。毎回実体照合、design.json storage.automatic_handoff.checkpointから復元。原本/primitive0/頬/鼻/こめかみ/非対象/67骨/全保護属性/正式BLEND/固定登録維持。3120px/m、正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- 前回復元比較 r00_comparison.png 282144 bytes SHA-256 d5d0944683cc449c8414d4ef534c339c32a442a2653849371ac2e104d7ab4da6、ローカル/チャット。旧比較/ユーザー注記/復元コードの非公開参照不変。Dropbox固定・一時比較保持、正式モデル変更なし。
