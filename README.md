# 3DModel — 現在の引き継ぎ

## 現況（2026-12-11 JST）
- STAGE01-EYES-001 revision36 / R00-P3、保存GLB rev33。P0/P1/P2 CPU方式検証済み、R00/工程01未合格。C＋E2試作は修正前基準（C眼部153v/128quad＋顔接続、E2まつ毛30v/20quad、Dまぶた35v/24quad、楕円一体描画）。前回実比較との正面99.974%/側面99.996%画素一致、側面まつ毛4748px。旧rev33単独・部分復元・無効Gで代替禁止。
- **ZIP読取制限への対応**：非公開ページの固定参照をUTF-8実体復元チェックポイントへ変更。ce2_checkpoint_utf8.txt 634265 bytes SHA-256 1afbdfc74c44c1871c4104b4716de743819ac546507af529f23379aef7fae787。design.json incremental_checkpoint.full_redesign.r00_layout_result.last_visual_trial.utf8_checkpoint に実参照/取得方法/デコーダ。実テキスト再取得・本文SHA・格納ZIP/旧比較PNG/ユーザー注記WebPの復号SHA全一致確認、functions.execで実画像も復号表示。メタデータのみではない。旧ZIPは保全、主取得経路にしない。公開GitHubへ実体/画像/符号化データを置かない。
- 同一SHAテキストから空の一時ディレクトリに復号、ZIP内部3ファイル・楕円PNG SHA一致。抽出コードのROOTのみ一時パスへ変更し実行、新NPZ/検証JSON/比較PNG SHA完全一致。現環境の再現性確認済み。ただしfiles.materializeによる新テキストの直接コピーは不可視エラー、新チャット実行環境への移送未実証。非公開本文取得とPython移送を区別し、移送未完で完全引き継ぎ済みとしない。巨大データ展開や旧ZIP反復禁止。
- 次の造形は同一C＋E2を基準に原画/ユーザー赤まつ毛青眼部注記の側面白目・まつ毛位置関係/曲面形状を修正。参考GLBは手法のみ、原画100%一致不要だが外観を大きく変えず十分近づける。実姿勢/固定登録/α/遮蔽による輪郭比較・実メッシュ枠・画像直接表示。正式面品質/閉眼/視線/Blender/GPU/反対眼/動作未合格・未検証、R01/Muse・工程02以降禁止。今回造形変更なし。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。毎回実体照合、rev33不在ならdesign.json storage.automatic_handoff.checkpoint、参考不在ならreference_access。現環境の同一ローカルテキスト・試作実体・コード・画像照合済み。原本/primitive0/頬/鼻/こめかみ/非対象/67骨/全保護属性/正式BLEND/固定登録維持。3120px/m、正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- 復元比較 r00_comparison.png 282144 bytes SHA-256 d5d0944683cc449c8414d4ef534c339c32a442a2653849371ac2e104d7ab4da6。UTF-8非公開参照更新・本文/内容照合済み。旧ZIP/旧比較/注記/Dropbox固定・一時比較保全、正式モデル変更なし。
