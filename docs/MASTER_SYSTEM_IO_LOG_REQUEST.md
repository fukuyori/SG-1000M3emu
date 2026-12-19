# 日本SMS／Mark IIIの既存測定記録への照会案

2026-12-19、3335・3336。**未送信の過去提案。レモンは今回の投稿を不許可としたため、送信しない。** 外部への投稿・連絡は一度も行っていない。現在の作業は公開済み資料と許可済み参照コードの読取りであり、この草案の投稿許可待ちではない。以下は提案内容の履歴として残す。

## 過去に提案した内容と判断点

推奨は、下の文面で[回路・日本SMSの実測を報告したスレッド](https://www.smspower.org/forums/15878-SG1000IISEGAMARKIIIAndJAPSMSSchematic)へ、既存記録の提供を尋ねること。相手は公開報告者または同じ基板で測定した人であり、回答が得られる時期は約束できない。レモンに極性を決めてもらう依頼ではない。測定条件とraw値が得られた後、ロクが現実装との差を評価する。

もう一つの選択は、外部連絡を行わず公開情報の追加を待つこと。この場合、3335・3336と、それに依存する3339は未完了のままになる。現在の互換構成Aを使用することと、実機仕様を確定することは分ける。

## 投稿文案

Subject: Existing measurements of Japanese SMS port $3E bit 2 and Mark III controls

Hello,

I am checking the hardware assumptions in a Sega 8-bit emulator and would appreciate help locating existing measurements or clarifications. I am looking for measurement records or diagnostic source, not BIOS or game ROM files.

For the Japanese SMS with 315-5297, the May 31, 2016 report in this thread says that clearing port $3E bit 2 disables the joypad ports. The general Port3E documentation describes setting that bit as disabling I/O. Is there a correction or a recorded comparison of both values on a Japanese SMS?

If existing logs are available, the useful details would be the board revision, BIOS and cartridge/flashcart, the exact $3E/$3F values, the OUT/IN instruction forms and full 16-bit I/O addresses, and raw C0/C1/DC/DD readings with a button released, held, then released again. Tracking a known button change would distinguish a responding pad from an open bus that happens to read the same value. Information about whether the test ran from ROM or RAM would also help.

For Mark III, the schematic and the 2018 SMS Test Suite reports support hardware media selection, but I have not found separate measurements for $3E bit 4 (RAM), bit 2 (I/O), or the effects of individual $3F bits. Are there existing raw logs or diagnostic source for those controls? The public 2018 slot test changes bits 7–5 together and keeps bits 4 and 2 unchanged, so I do not want to extend its result to untested bits.

A pointer to an existing post, source revision, or measurement record would be enough. I am not asking anyone to modify hardware or run a potentially unsafe RAM-disable test. Thank you.

## 記録を受け取った後

- bit2は押下／解放への追従を両極性で比較し、命令形式・上位アドレス・媒体条件が同じか確認する。矛盾が残ればログの不足項目だけを再確認し、誤記と推測で処理しない。
- Mark IIIはslot・RAM・I/O・$3F・DDの各根拠を別々に更新する。RAM切断中にcode/stack/logを失った結果は採用しない。
- 3335・3336の結論に従って3339へ進む。修正が不要な部分と必要な部分を分け、回帰検証後に記録する。
