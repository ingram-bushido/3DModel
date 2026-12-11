# 3DModel — 現在の引き継ぎ

## 現況（2026-12-11 JST）
- STAGE01-EYES-001 revision36 / R00-P3、保存GLB rev33。P0/P1/P2 CPU方式検証済み、R00/工程01未合格。修正前基準C＋E2（C眼部153v/128quad＋顔接続、E2まつ毛30v/20quad、Dまぶた35v/24quad、楕円一体描画）。旧rev33単独・無効Gで代替禁止。前回の完全RGB再現は正面99.974%/側面99.996%画素一致。
- 非公開UTF-8正本 ce2_checkpoint_utf8.txt 634265 bytes SHA-256 1afbdfc74c44c1871c4104b4716de743819ac546507af529f23379aef7fae787。design.json incremental_checkpoint.full_redesign.r00_layout_result.last_visual_trial.utf8_checkpoint に取得/復号手順。本文・ZIP全メンバー・NPZ13配列・旧比較/赤青注記の実データSHA一致、別チャットからの取得済み。ただしPythonへの直接移送は不可視エラー。公開GitHubへ実体/画像/符号化データ掲載禁止。
- **今回の復元**：保存コードと原本実体から12/13 NPY配列をPythonで完全復元、個別SHA一致。皮膚・眼/まつ毛/まぶたの形状と面・まつ毛/まぶたRGBA。固定登録・実姿勢・画素深度・αによる正面眼16042/まつ毛11684、側面眼6515/まつ毛4748px一致。design.json r00_layout_result.current_geometry_alpha_recovery に手順・各SHA。虹彩RGBAのPython移送は未完、完全RGB比較とは扱わない。ローカル配列・コード不在なら保存コード該当行から再現しSHA照合。旧試作を代替画像で置換しない。
- **断面変更試験：不採用**。正面眼可視輪郭完全維持、側面こめかみ側白目（楕円領域解析）190→1747px、鼻側2187→53px。ただし正面まつ毛11684→8344px、まつ毛/皮膚258交差面ペア（描画領域147）、まぶた/皮膚128、皮膚隣接面90度超0→4。既存板に同じ断面変換を適用する案は棄却。C＋E2正本は変更なし。design.json r00_layout_result.current_section_diagnostic に式・結果・再開点。
- 次は眼部外側の断面と独立まつ毛・まぶた板全体の曲率/配置を整合させる一案の構造検証。側面白目の関係、正面描画輪郭、干渉、面品質、非対象保護を同時判定。参考GLBは手法のみ、原画100%一致不要だが外観を大きく変えない。赤青実注記、実投影/α/遮蔽、輪郭/メッシュ枠、Python直接画像表示。正式面品質/閉眼/視線/Blender/GPU/反対眼/動作未合格・未検証。R01/Muse/工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。毎回照合、不在ならdesign.json storage.automatic_handoff.checkpoint / reference_access。原本/primitive0/頬/鼻/こめかみ/非対象/67骨/全保護属性/正式BLEND/固定登録維持。3120px/m、正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- 旧復元比較 r00_comparison.png 282144 bytes SHA-256 d5d0944683cc449c8414d4ef534c339c32a442a2653849371ac2e104d7ab4da6。非公開UTF-8・旧ZIP・旧比較・注記・Dropbox固定/一時比較保全。今回の12配列/コード/比較はローカルのみ。GitHubに復元手順・ハッシュ・検証結果固定記録。新正式モデルなし、完全RGB引き継ぎ未達。
