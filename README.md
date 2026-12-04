# 3DModel — 現在の引き継ぎ

## 現況（2026-12-04 JST）
- **工程00合格・工程01未合格。Python自動造形を停止し、Blenderの対話的GUI造形へ変更。工程02以降禁止。**
- STAGE01-EYES-001 revision 7 / READY（指示コミット43eacdb）。rev6指示は撤回、返却なし。GPTは設計・合否判定、MuseはGUI造形・実描画・検証・保存。恒久仕様AGENTS.md、現行指示working/task.md。
- 最初にMuseが実GUIで目元の選択・Poly Build等の局所編集・視点変更・保存再読込を実証。GUIが使用不能ならBLOCKED_GUIを固定JSONに返却し停止。Python自動造形へ戻らない。実証成功なら同一作業内で工程01の実装継続。ユーザーの手動操作・追加費用は要求しない。

## 現在の進捗（Muse報告・未審査）
- rev7皮膚v2: 両目パッチ完成との報告（Rリム最大0.13mm、L最大0.34mm、自己交差0）。画像実体なし、リモートmuse-workはrev5 38dbccdのまま。皮膚ゲート・GUI実操作・保護結果は独立未検証。
- 追加指示b5d8a3c: 取得済みGUI画面を先に直接添付し、原本前後の全顔/側面/斜め/拡大/ワイヤー/クレイ/原画重ね合わせを提示。皮膚の視覚確認まで後続部品へ進まない。以後各進捗に画像実体必須。rev7継続、再着手不要。

## 制作基準
- original/model.glb（117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da）から目元局所のみ再構築。原本・原画・旧BLEND/GLB変更禁止。工程00の原画登録と有効検証データを再利用。
- 工程00基準 muse-work 05b5bb7 / JSON blob b2b38ccebb8b0e3a9a8f751b4a725eb12ce2b434。3120px/m正投影、角度/du/dv 正面0/1252.7096/3285.2456、左90/1183.4812/3266.0404、右-90/1308.5188/3260.7904、背180/1241.67008/3251.00496。実寸固定。
- rev6の局所編集範囲維持: 目元primitive1～4の必要最小連続領域、旧内部境界C・外枠の局所再構築可。身体primitive0、身体側接続固定点、非対象顔曲面/外形、67骨/逆バインド、原本画像/アクション保護。非対象変更不可。

## 制作手順・合格条件
- GUIで少数の辺から四角面の開口/連続まぶた→白目単独→独立虹彩→独立まつ毛を造形し、正面・両側面・両斜め・断面を随時確認。白目は非球面支持面/白色眼窩＋黒目浮遊法を比較。旧3層の重複/不要描画を許可領域内で解消。低密度形状成立後に細分化。各段階の欠陥を修正してから次へ。
- Pythonは原画配置/カメラ、読み取り測定、交差/保護検査、描画/保存/出力、限定データ転写補助のみ。Basis自動生成/一括ワープ/数値最適化は禁止。GUIにコードを貼って造形することも不可。保存BLENDと実操作記録が制作正本。検証・出力の再現性は維持し、形状の全自動再生成要求は撤回。
- 構造健全性・視覚・非対象保護・固定登録の全主要輪郭2%目標は緩和しない。実GUI前後画面と全方向比較を画像実体で添付。

## 最新返却・制約
- rev5不採用: muse-work 38dbccdb093eab76362c5b10160b2fc0fa7bf554 / JSON blob 65a780f2ad8c9e6974cc5895d156dded7c93bf54 / script blob 7900b3bd395e60bb2276e065738c43f234e9b4f8。自己交差613ペア、皮膚/まつ毛/白目破綻。10変形方式不成功。rev4/5形状は診断履歴のみ、再採用禁止。
- rev5 BLEND SHA 4d3ccbf780be1a832564acd9d0bb57c1252abec6d3cab42d2dccdd08c880094c / GLB SHA b75f017fcabe49f470fec356ac612c46f67185ea81e35eae6f4045837e58ab0d。GPTはLFSポインタ・JSON・コード・添付画像を確認、モデル/元PNG実体と独立Blender再実行は未検証。Museの対話造形能力は未検証。UE5/最終Blink・gaze未検証。
- 固定5パス working/character_rebase.blend、working/diagnostic_rebase.glb、working/muse_result.json、working/comparison.png、scripts/muse_stage01.py をmuse-workへ返却・再取得照合。BLOCKED_GUI時はJSONのみ更新可。過去記録はGit履歴のみ。main変更は指示・管理文書のみ。
