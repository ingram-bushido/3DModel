# 3DModel — 現在の引き継ぎ

## 現況（2026-12-04 JST）
- **工程00合格・工程01未合格。一作業一形状・GPT逐次審査方式に変更。工程02以降禁止。**
- 現行 STAGE01-EYES-001 revision 8 / R-UPPER-RIM-001 / READY（指示コミットa698d0a）。右目（画面左）の上側開口縁1本のみ。GPTが部分合格を出すまで次の部位・左目へ進まない。工程01全体を一回で実行しない。
- AGENTS.md恒久仕様、working/task.md現行指示。MuseはBlender GUI造形、GPTは設計・部分審査。Pythonは測定・保護・描画・保存補助に限定。数値による自動造形禁止。

## 現在の再開点
- rev7皮膚v2/転写v3は添付画像で外周破片・折れ・パッチ境界の異常を確認し不合格。Museは局所修正中と報告。実GUIによる操作はMuse報告、実操作・作業BLEND・数値検証は独立未確認。
- muse-work先端は38dbccd（rev5）を確認。rev7実体は未返却。現在のローカル作業BLENDを保全してSHAと再開点を記録し、健全部分のみ再利用。無条件の全再構築は禁止。rev5形状は不採用、履歴のみ。
- 原本 original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。原本/原画/旧BLEND・GLB変更禁止。身体primitive0、身体側固定点、非対象顔曲面/外形、67骨/逆バインド、原本画像/アクション保護。rev6/7局所編集範囲維持。
- 工程00基準 muse-work 05b5bb7 / JSON blob b2b38ccebb8b0e3a9a8f751b4a725eb12ce2b434。3120px/m正投影、角度/du/dv 正面0/1252.7096/3285.2456、左90/1183.4812/3266.0404、右-90/1308.5188/3260.7904、背180/1241.67008/3251.00496。実寸・登録固定。

## 今回の一作業
- 右目皮膚の上側開口縁（まつ毛外側上端ではない）をGUIで少数の頂点による連続エッジ列として構築。必要なら独立エッジ列可。原画正面/対応側面・斜めで滑らかな曲率、目頭/目尻、奥行きを確認。重複/折返し/自己交差なし。固定登録の双方向誤差・目幅2%目標維持。
- 左目・下縁・内壁・外周・白目・虹彩・まつ毛を編集しない。部分未完成を全体合格としない一方、未構築の部品を今回の不合格理由にしない。次はGPT審査後に一作業だけ発行。
- 保存BLEND、局所前後の実GUI、原画重ね合わせ、全顔保護確認、測定結果を提出。各小作業の重い全レンダー・全身再監査・GLB再出力は省略し、必要検証と統合時の全検証は維持。
- 固定working/character_rebase.blend、working/comparison.png、working/muse_result.jsonをmuse-workに保存・再取得照合。scripts/muse_stage01.pyは必要時のみ更新。diagnostic_rebase.glbは旧版のまま明記。画像実体をチャットに直接添付し返却後停止。連番ファイル禁止。

## 返却識別・未検証
- rev5: 38dbccdb093eab76362c5b10160b2fc0fa7bf554 / JSON blob 65a780f2ad8c9e6974cc5895d156dded7c93bf54。BLEND SHA 4d3ccbf780be1a832564acd9d0bb57c1252abec6d3cab42d2dccdd08c880094c、GLB SHA b75f017fcabe49f470fec356ac612c46f67185ea81e35eae6f4045837e58ab0d。GPTはLFSポインタ確認済み、実体未取得。
- rev7の皮膚修正完了・形状品質・保護検証、最終Blink/gaze、UE5未検証。過去記録はGit履歴のみ。main変更は指示・管理文書のみ。
