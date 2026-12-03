# GPT → Muse 作業指示（固定パス）
- task_id: SETUP-001
- 状態: READY（接続・実行試験待ち）
- 発行: GPT / 2026-12-03 JST
- 指示元: main
- 実行・返却先: muse-work
- 目的: 実モデルの読み込み・描画・Git LFS取得・結果返却の往復を確立する。今回は形状編集を行わない。

## 実行手順
1. ユーザーが許可した GitHub 認証でこのリポジトリを取得。既存作業ツリーに未コミット変更がある場合は触れず別作業ツリーを利用。main の AGENTS.md / README.md / working/task.md を読む。実行対象ブランチ muse-work を取得し、main の指示と同じ task_id であることを確認。認証情報をファイル・ログ・チャットに記載しない。
2. Git LFS の実体を取得し、原本 original/model.glb（117284996 bytes、SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da）、編集正本 working/character.blend（23192721 bytes、SHA-256 0cebfeb8010634b8d530befe6304f45650a50b7b7d35e305d9bb8b0e54f65020）を実ファイルで照合。ポインタだけ、ハッシュ違い、取得不能なら BLOCKED。
3. Blender 実行可能環境を確認（版、OS、実行方法）。実ファイルを Blender で別々に読み込み、オブジェクト・メッシュ・骨・画像・面構成を計測。正本と原本を同じ休止姿勢・正投影カメラ・スケールで頭部全体の正面、左右斜め、左右側面を実描画。ソリッド表示と可能ならセル調表示。比較条件を記録。読み込みだけでモデル保存しない。原本と正本は絶対に変更しない。原画は既存 reference/ を利用し、登録が未確定なら未検証と記す。
4. 比較画像を muse-work の working/comparison.png に保存（main の画像は維持）。実行・再現コードが新規に必要なら scripts/muse_setup_check.py に固定保存。既存の再現コードを変更しない。出力画像を Git LFS で扱う既存設定に従う。
5. working/muse_result.json に task_id, status（RESULT_READY または BLOCKED）, input_commit, input_files（path, sha256, size）, environment, commands, mesh_counts, render_conditions, evidence_files（path, sha256, size）, checks（PASS/FAIL/NOT_RUN と根拠）, blockers, unverified, next_resume を記録。モデル編集なし、前後SHA一致を明記。実行不能な項目は NOT_RUN とし、成功を推測しない。結果・必要な証拠のみ muse-work にコミットし push。再取得してSHAと結果を照合。main に push・merge しない。
6. チャットでは task_id、結果コミットSHA、阻害要因を報告。GPT が結果を検査し、接続試験の合否を決める。工程01の合格を意味しない。

## 禁止事項
- original/、approved/、final/、working/character.blend、既存GLB、4K画像、リグ、既存スクリプトを変更しない。
- 追加の有料API・契約・外部サービスを勝手に利用しない。認証・権限・費用の承認はユーザー本人が行う。
- 指示されていない造形・テクスチャ変更、main への直接書き込み、強制push、履歴改変は禁止。
