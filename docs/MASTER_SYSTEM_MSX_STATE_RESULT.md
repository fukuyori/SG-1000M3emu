# MSXマッパー用の保存形式6

2026-12-19、tque3299。メインがPowerShellからPATHのSigma0.15.5で実行し、最終110件、失敗0を確認した。

## 実装した範囲

- 保存形式を6へ更新した。MAPPER-KIND4の通常MSX方式を新しい形式の構成として識別し、旧v1〜v5へ読み替えない。
- V5-PARTSを既存の固定V4表、I/Oの3セル、YM-STATE7,608バイト、音声の7セルから独立して固定した。現在のPARTSから旧v5のレイアウトを推定しない。
- v5とv6はbody127,516バイトで同じ。13セルヘッダーを含む全体は127,630バイト。読込は長さだけで形式を推測せず、versionと長さを組み合わせる。
- v5はPROFILE-V5?で当時の構成だけ受け入れ、専用V5-PARTS-INで復元する。v1〜v4の専用表も維持する。新v6でも既存のI/O・YM・音声状態の候補検査を行う。
- 新しい機械変数やBANKSセルは追加していない。MAPPER4バイトが4ラッチを保存し、新MSXではBANKS3セルを写像に使わない。未使用BANKSの保存値を再写像時に消去・再導出しない契約で試験する。

マッパー本体、4ラッチの初期値2/3/0/1、r0→$8000・r1→$A000・r2→$4000・r3→$6000の8KiB窓、CLIのmsx指定、ROM上限1MiBの維持はメインの実装範囲。状態コードだけを変えればマッパー実装が完成するわけではない。

## 用意した試験

`test_msx_state.py`は生成した512KiBカートリッジを使う。各8KiBページを別のタグで満たし、実行コードだけを各ページの先頭へ置く。私有ゲームROMの複製や配布は行わない。

| 項目 | 試験内容 |
|---|---|
| 起動 | 4ラッチ2/3/0/1と未使用BANKSの初期0 |
| 8KiB写像 | 全4レジスターへ33〜36を設定し、各窓末尾のタグを照合 |
| 保存継続 | SMSモデル0/4〜15で同・別プロセス復元後の全PARTSとPCMを照合。12〜15は既存どおりNTSCのみ |
| 未使用履歴 | BANKSへ99/100/101を保存し、写像に使用せずそのまま復元することを確認 |
| カート切断 | 接続制御のある構成で切断中に保存。復元後の無効なラッチ書込みを抑止し、再接続して同じ写像・継続を得る |
| 旧形式拒否 | 新mapper4を名乗るv1〜v5ヘッダーを既知サイズで作り、拒否後の機械と.savの不変を確認 |
| 破損 | 長さ不足・過剰・magic破損で拒否後の機械と.savを確認 |
| 実履歴v5 | fe8d381または同runtimeの3cef453で実際にv5を生成し、従来マッパー・各モデルの同・別プロセス継続を比較 |

最終110件が成功。旧状態198、I/O180、バス36、FM117、高さ23、mapper状態28も成功し、保存対象187項目欠落0を確認した。

## 再現コマンド

過去のstate4用baseline-sourceを使わず、形式5の実装を含む私的ディレクトリを用意する。例はメインが準備する`.work/mastersystem-stage6/baseline-v5`。

```powershell
python emu/sega/tests/test_msx_state.py --baseline .work/mastersystem-stage6/baseline-v5
python emu/sega/tests/test_state_compat.py
python emu/sega/tests/test_io_state.py
python emu/sega/tests/test_bus_state.py
python emu/sega/tests/test_fm_state.py
python emu/sega/tests/test_state_height.py
python emu/sega/tests/test_mapper_state.py
python emu/sega/tests/test_state.py
```

実行体はPATH上のsigma。旧試験の現行保存versionの期待値は6へ変更したが、履歴v1〜v5の期待値はその形式のまま維持する。

本担当はruntimeの他のファイル、ROM容量、ローダー、公開配布物を変更していない。新たなテスト実行、昇格要求、Git・tque操作も行っていない。
