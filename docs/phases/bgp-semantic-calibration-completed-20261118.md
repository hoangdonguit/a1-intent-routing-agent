# BGP calibration hoàn tất và coverage guardv5 — 2026-11-18

Hai stage lab hoàn tất19entries:4pass/13fail/2environment_error. Đây không phải19modeltrials độc lập:8lượt control(4referencepass/4faultfail đúng kỳ vọng),8candidatev10/compiledfail,3configuration chẩn đoán(1fail/2error).4bước restoreexit0. Không có BGPmodel fullpass mới.

## Feature gây bất đồng đã tái hiện

- Saved candidate gốc:2disagreements tạiR2:prefix:192.168.2.0/24 vàtraffic:0:reachability(labpass/Batfishfail).
- Bỏ cácnetworkstatement không nối trực tiếp:0disagreements, nhưng candidate vẫnfail. Đây làcounterfactual, khôngmodelrepair.
- Reference cộng đúng1network192.168.2.0/24 tại transitR2: tái hiện đúng2disagreements.

Như vậy đã xác định được một ranh giới mô hình có đối chứng: nonconnected/transitorigination. Chưa chứng minh cơ chế nội bộ cụ thể(networkimport-check/selection/reorigination) vàkhông thể suy mọi origination kiểu này sai cấu hình.

## Sửa lớpcoverage, không sửa candidate

Adapterv5:`frr-cumulus-origination-coverage-v5`, thayv4. Guardchỉ chấp nhận dự đoán làm acceptanceevidence khi networkorigination nằm trongtập connectedprefix đãcalibration; nonconnected/alternateform ghi coveragegap/environment_error. Tất cả query routes/reachability/traceroute vàfailedassertions vẫn chạy, rawobservations vàdisagreements giữ nguyên. Không xóanetworkstatement, không chènroute hoặc chọn phía thuận lợi.

Đã dựng lại byte-exact mãv4 vàđối chiếuhash với planlab gốc: ngoàiimport/version vàguardblock mới, phần codequery còn nguyên. [Patchv4→v5](../../results/bgp-semantic-calibration-completed-20261118/adapter-v4-to-v5.patch).

Re-evaluation14eligible savedconfigs sử dụngFRRsyntax/Batfishv5 mới vàlabreports đúng configbytehash.8control giữ nguyên;2savedmodelvariants từfail→environment_error vìcoveragegap, không cópassmới. Cả2disagreements prefix/traffic vẫn đầyđủ. Utilitypairing đầu thiếuprefixpropertyIDs; bảnpairedcuối đã ápđúng canonicalIDs củaevaluator chính, giữbảntrước vàthêmtest chốngmấtbấtđồng. Không sửa19verdictlab gốc.

## Phạm vi ảnh hưởng

[Lexicalimpact](../../results/bgp-semantic-calibration-completed-20261118/impact.json):218materializedBGProundVN có117round chứa pattern, nhưng0round đóđãđếnBatfish(do failgate trước).108structuredBGPround không chứa pattern. Đây làscanround, không117trial, không phải chấm lạiprimary; B0 khôngcóLLMround được kêriêng ngoài scan.216VN/288structured và mọi resultgốc giữ nguyên.

177coretests+18opstests đạt. Root19entries đã xong; không chạy lại launcher cũ vì sourcegrader đã đổiv5. [Audit1659file,before/after vàprovenance](../../results/bgp-semantic-calibration-completed-20261118/audit.json).

## Trạng thái nghiệm thu

Đạt: controls eBGP, compilerkhông che lỗi lựa chọn model, ranhgiới nonconnectedorigination được chứng minh vàguard rõ ràng. Chưa đạt: tự sửaBGP02/model mới, semanticsadapter cho originationngoài connectedsubset, đối chứngđủ8dev với một policy mới đãkhóa. Compiler vẫnopt-in, chưa thay default hoặc primary. Static3candidatefullpass vàdemostatic/BGP cũ được giữ riêng.

Chưa sẵn sàng nộp; cònchốt phiên bản/luồng tái lập sạch vàreviewbộ nộp theo bảngnghiệmthu. Không cần chạy lại19lượt vừa hoàn tất.
