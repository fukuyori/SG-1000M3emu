# 別SMS実装と提供デモのI/O検証範囲

2026-12-19、tque 3273。Gearsystemの固定版を読取り比較した。実機仕様を確定する資料ではなく、別実装が選んだ動作の比較である。コード・定数の転載、移植、既存runtimeの変更は行っていない。

## 参照先とライセンス

- リポジトリ：[drhelius/Gearsystem](https://github.com/drhelius/Gearsystem)。固定commitは`81ce7fa48e5d180ba0ba3445dc0e6ee94f9a9d72`。
- [固定LICENSE](https://github.com/drhelius/Gearsystem/blob/81ce7fa48e5d180ba0ba3445dc0e6ee94f9a9d72/LICENSE)：GitHubの識別はGPL-3.0。確認したSmsIOPorts.cpp、YM2413.cppの個別ヘッダーはCopyright 2013 Ignacio Sanchez、GPL version 3 or later。この比較結果を理由にMITの本プロジェクトへコードを採用しない。
- 主要ファイルは[SmsIOPorts.h](https://github.com/drhelius/Gearsystem/blob/81ce7fa48e5d180ba0ba3445dc0e6ee94f9a9d72/src/SmsIOPorts.h)、[Memory.cpp](https://github.com/drhelius/Gearsystem/blob/81ce7fa48e5d180ba0ba3445dc0e6ee94f9a9d72/src/Memory.cpp)、[Input.h](https://github.com/drhelius/Gearsystem/blob/81ce7fa48e5d180ba0ba3445dc0e6ee94f9a9d72/src/Input.h)、[Audio.h](https://github.com/drhelius/Gearsystem/blob/81ce7fa48e5d180ba0ba3445dc0e6ee94f9a9d72/src/Audio.h)、[YM2413.cpp](https://github.com/drhelius/Gearsystem/blob/81ce7fa48e5d180ba0ba3445dc0e6ee94f9a9d72/src/YM2413.cpp)。
- 私的な参照コピーは`.work/mastersystem-io-reference/gearsystem/`のみ。組込みFMコアのライセンス・末端読戻しを追加取得する呼出しは中断されたため、その内容は今回の確認済み範囲へ含めない。

## 実装上の選択の比較

| 対象 | 固定版Gearsystemで確認した処理 | 本プロジェクトへの含意 |
|---|---|---|
| $3E bit2 | Memory::SetPort3EはGame Gear以外で0をI/O有効、1を無効としてラッチを更新。日本版だけ逆極性にする分岐はこの関数にない | 日本版極性を実機で確定した根拠にはならない。既存の日本版-4626保護を解除する結論にはしない |
| $3Eの媒体 | カート、BIOS、拡張、カードの順に一つのmedia slotを選ぶ分岐を持つ。今回確認した同関数ではbit4によるRAM切断処理を見ていない | これは媒体選択の実装方針。実機の複数媒体の電気的競合や、本プロジェクトの未接続方針へそのまま採用しない |
| $3E/$3Fのミラー | $00〜$3Fの書込みを偶数／奇数で分ける。日本版や実在Mark IIIだけの完全アドレス指定分岐は、この通常ポート処理にはない | 本プロジェクトの日本版デコードとの差を記録するだけで、どちらが実機どおりかは一次資料で判定する |
| $DDのTH | CartridgeJapanSMSではTH出力ラッチの読戻し反映をスキップ。Input::GetPortDDは通常上位を1にしている | 本プロジェクトの日本版TH読戻し期待値と同一ではない。別実装があることを実測の代わりにしない |
| Mark III | 通常I/O内に日本版ゾーン判定とMarkIIILink周辺機器の分岐を確認したが、Mark III＋純正FM Unitを独立した厳密な機種デコードとして表すかは確定できなかった | MarkIIILinkの存在を純正FM Unit対応の証拠にしない |
| FMポートの読出し | 周辺機器分岐に入らない場合、$F0〜$FF全体を同じAudio::YM2413Readへ渡す。通常パッドの偶奇分岐より先に分かれる | 日本版$F2だけが固有という一次資料とは粒度が違う。これだけで全ミラーを期待値化しない |
| FM制御の書込み | Audio::YM2413Writeは正確に$F2のときだけPSG/FM有効フラグを変更。日本版の0/1/2/3はPSG/FM/消音/両方、非日本版はPSGを有効に保ちbit0でFMを切り替える | 出力選択に対する実装上の選択。Mark IIIのPSGが回路上停止するか、音量比でほぼ聞こえないかの判断とは別 |
| $F0/$F1等の書込みミラー | SmsIOPortsは$F0〜$FFをAudioへ渡し、YM2413ラッパーも下位コアへ渡す。末端コアのデコードは今回未確認 | 呼出し範囲と実際に受理する範囲を混同しない |
| $F2読戻し・カウンター | AudioとYM2413ラッパーは下位のYM2413Readを呼ぶ。今回の取得・確認範囲では、返る全8 bitやC-Syncカウンターの実装を確定できない | 「カウンターなし」「固定ラッチ値」と断定しない。日本版$F2一次測定の代用にもならない |
| 低位未接続I/O | $00〜$3F読出しは$FF固定 | 既に確認したSMS IIでも$78を得る実測と区別。本プロジェクトの保持バス近似を否定・肯定する実機資料ではない |

今回の読取り範囲だけでは、MemoryのI/O有効ラッチが全アクセス経路でどのように使用されるかまで追跡していない。関数内の極性と、CPU実行時のすべてのI/O遮断動作を同一の確認結果として報告しない。

比較から得られるのは、既存エミュレーターにもゾーン判定・簡略デコード・出力選択の設計差があるという事実である。日本版$3E bit2とMark IIIの固有デコードを、単独実装の多数決やコピーで決定しない。[一次資料を整理したFM I/O調査](MASTER_SYSTEM_FM_IO_FACTS.md)、メインが調査したMiSTer／MAMEとの照合へ戻して判断する。

## 提供デモで検証できること

ZIPのROMを抽出・改変せず、同梱READMEと既存の観測記録を照合した。実行内容は基準確認と[段階3のデモ検証](MASTER_SYSTEM_DEMO_STAGE3.md)の履歴、メインの今回の追加観測を区別する。

| 資料 | 検証できる範囲 | それだけでは確定できないこと |
|---|---|---|
| RetroRegen v0.1.11 | 同梱READMEはRAM8KiB/VRAM16KiB、CPU・割込み・スプライト、映像、PSG、FMがある場合の音階と5ドラム、パッド等を説明。System Infoで地域・FM応答の分類を観測できる | 音・映像の一部は人が判定する設計。自動PASSを全音源のPCM・アナログ音質・全I/Oミラー・日本版bit2極性の合格としない |
| SMS Test Suite 0.36 | 提供ZIPは32KiB ROMのみでREADMEなし。既存のメニュー観測でVideo/Audio/Pad/System Infoを確認。CPU実行・停止ポートのログを取る用途 | 起動完了や機種表示だけでは未実装のFM回路・日本版bit2を確認できない |
| SMSmemtest0.40 | RAM/VRAM等の既存検証結果と新構成を比較する用途 | FMの検出・音質や$F2上位カウンターは対象外 |
| Color & Switch Test | カラーバー、パッド等の表示・入力変化の観測 | FMのポートデコードや日本版メモリー制御の全範囲は確定できない |
| 4MiB Everdrive Test | 容量・バンク拡張後の試験候補 | 現上限1MiBでは拒否し、今回実行済み・合格とはしない |

メインから受領した今回の観測では、Suite0.36の内部11はboot frame4、OUT $3E,$AC（pc_after=2182）で既存の-4626保護に到達し、0/9はHardware Infoへ進んだ。これは保護が試験の進行を止める具体例であり、$ACを日本版で受理してよいという実機上の証明ではない。

同じくRetroRegenは0/9/11でSystem Infoへ進み、11はJAPAN/FM NONEと表示した。FM検出では$F2への1/0交互書込みと読出しを7組、その後の0書込みを観測したが、この経路では$3Eの操作が観測されていない。したがって「RetroRegenで日本版・FMなしと表示できた」ことは、日本版$3E bit2極性を通過・検証した意味にはならない。

RetroRegenの同梱ライセンスは利用・配布・派生物に条件を持つため、未改変の私有ZIPを手元の試験だけに使う。公開した試験説明とROMの再配布許可を混同しない。現ディレクトリには追加のVGM楽曲ZIPもあるが、診断ROMの5本と混ぜて試験件数へ数えない。

本担当は今回Gearsystemを実行していない。メインから受領したデモ結果を、本担当が新たに再実行した結果としては記載していない。Git・tque、既存コード、ROMは変更していない。
