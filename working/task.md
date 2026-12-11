# GPT直接作業（固定パス）
- task_id: STAGE01-EYES-001
- revision: 36（保存GLB実体rev33）
- subtask: R-EYE-RESET-R00-P3
- 状態: GPT_R00_P3_CE2_PARTIAL_GEOMETRY_RECOVERED_RAW_CHECKPOINT_BLOCKED
- 更新: 2026-12-11 JST

## 正本・保護
- AGENTS.md / design.json incremental_checkpoint.full_redesign を適用。P0/P1/P2 CPU方式検証済み、再審査不要。P3/R00/工程01未合格。原本/primitive0/頬/鼻/こめかみ/非対象顔/67骨/保護属性/固定登録/元画像/アクション/正式BLEND保護。独立第4部品、参考直接流用、R01/Muse/工程02以降禁止。
- 毎回 rev33 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea、原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281 を照合。rev33不在時はdesign.json storage.automatic_handoff.checkpointの復元手順。現環境でrev33、原本、参考GLB、4原画、旧rev33復元コードのSHA一致。楕円画像と旧比較の実画素は未取得。

## 現行試作と再開
- 旧rev33は保護・復元用入力であり、直前のC＋E2試作ではない。前回C眼部153v/128quad＋既存顔連続部、E2まつ毛30v/20quad、Dまぶた35v/24quad、楕円一体描画を記録式から実際に再構成。肌31/37調和補完数も旧値一致。元の実姿勢/morph/skin/UV/α/深度/顔遮蔽、固定登録の正面/側面408×252を旧実比較に照合。RGB正面102789/102816、側面102812/102816一致（99.974%/99.996%）、側面まつ毛4748px一致。旧試作バイト一致や外観合格とはしない。新配列のSHAは2回実行で一致。修正前比較基準として保持し、旧rev33やGへ差戻し禁止。
- 現行試作実体のコンパクトチェックポイント ce2_checkpoint.zip 187352 bytes SHA-256 e2343df9169d75fc75c20f405e6c5d96f86f86428c79ab41cdb50755a7ab2a1f を非公開ページへ保存、アップロードSHA/掲載確認。NPZ実頂点/面/四角面/RGBA・実行コード・検証JSONを収録。design.json r00_layout_result.last_visual_trial.checkpoint に取得参照・全SHA・実行条件。ZIPの独立raw再取得/別チャット取得は未実証。正式GLBではない。別チャットで取得失敗時は記録式・正本コードと実際の楕円画像から再構成し、既知の不一致を無視しない。原本/rev33の旧モデル投影を代替禁止。
- ユーザー明示：参考GLBは手法のみ。原画100%一致不要だが外観を大きく変えず十分近づける。ユーザー赤まつ毛/青眼部注記（design.json user_visual_guide）の実画像を確認。側面白目とまつ毛の位置関係を最優先。次の単一作業は実体取得/照合したC＋E2から、正しい実投影/α/遮蔽で原画・ユーザー注記と比較し、具体的な構造上の修正を一案検証。生成線画やGの誤投影、完全一致強制、局所反復、保護範囲編集禁止。比較画像を直接表示。正式面品質/閉眼/視線/反対眼/Blender/GPU/連続動作未合格・未検証。

## 今回の引き継ぎ結果・再開点
- C＋E2非公開ZIPはページ掲載/サイズ確認済みだが、read_page_referenceはZIP非対応、files.materializeは不可視エラー（元会話ID/ページ参照ID/Library ID）。ZIP/NPZ/実行コードの実バイトSHA未照合。前回実比較とユーザー赤青注記は参照応答のサイズ/SHA一致、画素取得不可。楕円アトラス未取得。
- Git 51aea314... のC/D復元式、6607286c... の板曲面式およびE2移動式から原本実姿勢の局所診断配列を部分再構成。C153v/128quad、E2 30v/20quad、D35v/24quad、外側270頂点完全不変。Cの法線反転247、最小面積比0.04667013475188671、p05約0.30084053635、縮退0は記録値と一致。Pythonで同縮尺の原画・物理メッシュ枠を直接表示。描画/遮蔽/前回外観同一性は未検証、正式形状変更なし。
- 次回はC＋E2の実体・コード・旧比較・ユーザー実注記の実バイト取得と照合を最優先。部分復元配列や旧rev33を現行外観の代用にしない。詳細はdesign.json last_visual_trial.current_handoff。部分配列/コードはローカルのみ、固定実体・コードを更新したとは扱わない。側面修正は照合完了後。

## 保存
- 新しい実体チェックポイントは上記非公開ページの1 ZIP。局所診断実体ce2_trial.npz 198133 bytes SHA-256 0316453441385e9ef94ea51eaeac6819ec73ec5fc79f1a70007d972d944b41ed、実行コード11200 bytes SHA-256 19e8a1f75e6d8aa6c61a9e58bf3d66ff914b8a6f3dc12c2a2a5fa00018f08187。前回復元比較 r00_comparison.png 282144 bytes SHA-256 d5d0944683cc449c8414d4ef534c339c32a442a2653849371ac2e104d7ab4da6、ローカル/チャット。旧比較およびユーザー注記は既存非公開参照。Dropbox旧固定/一時比較不変、正式モデル変更なし。
