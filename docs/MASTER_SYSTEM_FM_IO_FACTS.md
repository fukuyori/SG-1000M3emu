# FMポートと機種別の音源切替

2026-12-19、tque 3253。資料調査のみ。実装、診断ROMの実行、実機での測定・試聴は行っていない。他エミュレーターのソースは参照していない。日本版SMS、Mark III＋純正FM Sound Unit、FMなしを分ける。第三者製FMボードの挙動を純正機へ一般化しない。

## 資料の扱い

一般表は[Audio Control Port](https://www.smspower.org/Development/AudioControlPort)と[FM Chip Detection](https://www.smspower.org/Development/FMChipDetection)。前者は2019年の実機試験を反映しているが、FMなし時の固定値など、前提が十分示されていない説明も残る。後者の検出手順は接続と読出しの検査であり、発音品質や全ポートの実機仕様を保証するものではない。

優先する一次報告は、Charles MacDonaldの2016年の日本版SMS測定、およびApolloBoyの2019年・2020年の機種別ACPTest実機報告である。古い回路図による説明と、その後に報告された図の誤り・再測定を区別する。[日本版SMS測定](https://www.smspower.org/forums/15878-SG1000IISEGAMARKIIIAndJAPSMSSchematic)、[ACPTest実機報告](https://www.smspower.org/forums/17760-FMPSGMixTestingTheAudioControlPort)

## ポートの役割と読出し

| 構成 | $F0書込み | $F1書込み | $F2書込み | $F2読出し |
|---|---|---|---|---|
| 日本版SMS内蔵FM | YM2413のレジスター選択 | 選択したレジスターへのデータ | bits1..0で音源の出力を選択 | bits1..0は書込値、bits4..2は0、bits7..5は後述のカウンター |
| Mark III＋純正FM Unit | YM2413のレジスター選択 | 選択したレジスターへのデータ | bit0でFM出力を選択。bit1では独立したPSG制御ができない | bit0を読戻し、bit1は0という再測定。上位・未駆動ビットを日本版SMSと共通化しない |
| FMなし | FMレジスターとして受け付ける根拠なし | 同左 | FMのラッチを新設しない | 既存のパッドデコード、無効化、未接続バスの条件に従う。FMありの読戻しを返さない |

$F0/$F1を読むとYM2413のレジスターや状態が返るという根拠は、このSMS用の資料では確認していない。書込みポートと、CPUから読んだ際にほかの回路が返す値を分ける。一般の[I/O一覧](https://www.smspower.org/Development/IOPortMap)では海外機の$F0/$F1読出しはパッド領域だが、これを日本版SMSやFM Unit接続時にまで適用しない。

日本版の$F2はほかへミラーしないとのCharles MacDonaldの2016-05-07測定がある。日本版パッドは$C0/$C1と$DC/$DDだけで、$F2とは分かれる。$F0/$F1を含む全ミラーの境界値は、$F2の観測だけからは確定しない。[2016-05-07・05-31の測定](https://www.smspower.org/forums/15878-SG1000IISEGAMARKIIIAndJAPSMSSchematic)

## 出力選択の独立期待値

ApolloBoyの2019-12-22報告と、Mark III＋FM Unitの2020-03-25再測定に基づく。表の読戻しはテストが表示した制御部分であり、日本版の全8ビットが常にその値になるという意味ではない。

| 書込値 | 日本版SMS：聞こえる音源 | 日本版：制御部分の読戻し | Mark III＋FM Unit：聞こえる音源 | Mark III：制御部分の読戻し |
|---|---|---|---|---|
| 0 | PSG | 0 | PSG | 0 |
| 1 | FM | 1 | FM | 1 |
| 2 | 両方無音 | 2 | PSG | 0 |
| 3 | PSG＋FM | 3 | FM | 1 |

同報告では切替時に前の音が残らず、すぐ止まるとされる。Mark IIIの最初の報告には値3の読戻しが3となる箇所があったが、2020-03-25の再測定では1へ訂正されている。新しい測定を優先する。[音の切替と再測定](https://www.smspower.org/forums/17760-FMPSGMixTestingTheAudioControlPort)

日本版の初期値0＝PSGのみは、Charles MacDonaldの2016-05-07測定にも記載される。「bit1は単純なPSGミュートビット」とだけ説明すると、値0と2、1と3の関係を誤る。上表全体を期待値にする。出力を止めることを、YM2413やPSGの内部状態のリセットと混同しない。ミュート中の内部位相の厳密な継続は今回実測していない。

第三者のVileTimボードでは基板の版・接続本体によって値1の結果が異なるという2019年の報告がある。純正Mark IIIや日本版SMSを完成させた根拠に、この結果を混ぜない。[機種・ボード別の実測](https://www.smspower.org/forums/17760-FMPSGMixTestingTheAudioControlPort)

## 日本版$F2のカウンター

Charles MacDonaldは2016-05-07に、315-5297へ入るC-Syncで進む12ビットカウンターを報告した。読出しのD7、D6、D5は、それぞれカウンターのbit11、bit7、bit3となる。bits4..2は0、bits1..0は最後に書いた制御値である。2016-05-09には、C-Sync入力を切り離して手動でクロックを与え、4096回で繰り返すことを確かめた手順が記されている。[カウンター測定と手動クロック試験](https://www.smspower.org/forums/15878-SG1000IISEGAMARKIIIAndJAPSMSSchematic)

これはMark III FM Unitの機能ではない。日本版$F2の上位ビットを常時0とする、全8ビットを単純な書込ラッチとする、毎フレーム一律262だけ加算する、という実装の根拠にはならない。C-Syncには垂直同期期間の構造があり、測定者自身もフレーム当たりのカウントについて測定精度の留保を述べている。カウンターの初期位相・リセット条件・PALや高さ変更時の入力パルス列は未確定として残す。

## Mark III FM Unitの回路資料

Charles MacDonaldの2005-03-03説明では、FM Unitは$C0～$FF側のデコードを使い、対象の読出しでJOYKILLを作用させてパッドとの競合を避け、ラッチbit0とGNDをD0／D1へ出す。書込みではレジスター／データと音声制御ラッチを分ける。ただし同投稿は、参照図にD0をGNDへつなぐ誤記らしき箇所があるとも述べている。説明中にもラッチICの型番表記が混在するため、文章だけから完全なネットリストを作らない。[回路図の提示とCharlesの説明、2005-03-03](https://www.smspower.org/forums/6607-CartridgePinoutDiagram)

Esraelも2015-12-13に、EnriのFM Unit回路図と所有基板の配線追跡でD0／D2の接続に相違があると報告し、基板写真を添付している。したがって、古い図の「bit2は未駆動」という説明を、実基板との照合なしに全個体へ適用しない。[配線追跡と基板写真の報告](https://www.smspower.org/forums/14998-SonicFMHackEnablingPSGFMMixing)

2024-08-27のFM I/O address maskスレッドには、A7/A6とA2/A1を用いる`11xxx00x`というデコードの議論がある。同スレッドは$C0/$C1を読むPit Potとの競合を挙げるが、これはF0/F1側の選択についての記述であり、$F2ラッチまで同じ式で決めない。[デコードに関する議論、2024-08-27～29](https://www.smspower.org/forums/20225-FMIOAddressMask)

今回、紹介先の[Nigaの一次ページ](http://niga2.sytes.net/msx/mk3_opll.html)の本文と、そこがEnriから引用した図も取得して目視した。記事は2021年の表記を持つが、正確な公開・更新日は確認していない。同記事の**純正FM Unitを調べる節**は次の三つを区別している。

- `11xxx00x`への書込みでOPLLへアクセスする。
- `11xxx01x`の読書きで$F2制御ラッチへアクセスする。
- `11xxx0xx`の読出しでJOYSELを立ち上げ、パッドのデータ出力を禁止する。

これらはLS139にA1/A2と`/KBSEL`を入れる図、および前述の2005年の説明と整合する。F0/F1側はA0でレジスター／データを分ける一方、制御ラッチはF2だけでなくA0を無視する範囲を持つ、という調査上の期待値になる。ただし図の誤配線の指摘を解消したことや、すべてのミラーを実機測定したことにはしない。

Nigaの記事ではtakeda氏の純正FM Unitによる試聴協力を挙げ、FMが出る際にもPSGは音量比のためほぼ聞こえなくなる、と説明している。抵抗値を変更した個体では両音源を聞けたという報告もある。したがって上の「FMのみ」は純正構成での聴取結果であって、PSG発振器の停止を証明しない。アナログの重ね合わせと、エミュレーターで出力を完全にゼロにする近似は区別する。

記事後半のCPU下駄・CPLD・ミキサー新設・WAIT追加は作者の**自作改造回路**である。そのモードやタイミングを、純正FM Unitや日本版SMSの仕様として採用しない。特に後半にある値2でPSGを聞く記述は、前述の日本版SMS実機で値2が両音源無音となる結果を上書きする根拠にはならない。

[2005年の図・添付581](https://www.smspower.org/forums/download.php?id=581)、[Esraelのパターン側画像・9439](https://www.smspower.org/forums/download.php?id=9439)、[部品側・9438](https://www.smspower.org/forums/download.php?id=9438)、[重ね合わせ・9463](https://www.smspower.org/forums/download.php?id=9463)も目視参照した。図と基板描画では74LS139、74LS74、4066、YM2413が分離して描かれていることを確認したが、画像だけで全ネットを確定したわけではない。D0／D2の指摘の解消、実基板の導通、未駆動ビットの測定は未実施である。

私的な参照コピーは`.work/mastersystem-bus/`内のみで、画像・記事本文をGitへ転載しない。日本版SMS本体の外線図は別途確認済みでも、315-5297内部のデコードを示すものではない。Mark III本体とFM Unitの図も取り違えない。

## FMなしと検出手順

一般表の「海外FMなしは下位2ビットが常に2」という記述は、そのまま採用しない。2019年のACPTest報告はI/Oを切り離した読出しと戻した読出しを別々に表示し、FMなし海外機では異なる値が出ている。2020-03-26のFM UnitなしMark III実測も、書込操作ごとに異なる読出し値を示す。固定2や固定$FFでFMなしを表現すると、パッドの状態や未駆動バスを消してしまう。[FMなしを含む一次測定](https://www.smspower.org/forums/17760-FMPSGMixTestingTheAudioControlPort)

FM Chip Detectionの掲載手順は、$C000にある制御値を基に$3Eを操作し、$F2へ0／1を書いて下位3ビットを7回比較する。これには、$C000がその起動経路の正しい制御値であるという前提がある。Mark III本体にはBIOSがないため、この前提を無条件に置かない。また読戻しの成功は発音品質の試験ではない。[掲載手順と前提](https://www.smspower.org/Development/FMChipDetection)

## 日本版bit2の保留と独立して進められる範囲

日本版の$3E bit2極性は[既存の調査記録](MASTER_SYSTEM_IO_FACTS.md)のとおり未確定。Charles MacDonaldの2016-05-31報告ではパッドを切り離しても$F2は読めるため、FM検出成功だけではbit2極性を確定できない。今回も保護を外す根拠は得ていない。

独立して確定できるのは、YM2413本体の仕様調査、日本版とFM Unitを分けた出力選択の上表、制御ラッチと音源内部状態・カウンターを保存対象として洗い出すこと、資料から作る合成試験の期待値である。ポート全ミラー、FM Unitの未駆動ビット、日本版カウンターの厳密な時刻、実機のミュート位相・アナログ音量比は未確認として残す。

本書の期待値がまとまったことを、FM音源や実機プリセットの実装・検証完了とは扱わない。レモンの実機環境はないため、今回の資料確認を実機試験として報告しない。
