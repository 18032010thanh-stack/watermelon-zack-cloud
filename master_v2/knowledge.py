from pathlib import Path
import json
out=Path(__file__).resolve().parent
rows="""STORY|production/CHECKPOINT_WIP.md|658 khung proof không đủ chứng minh phim hoàn chỉnh|Đếm theo hợp các khoảng toàn cục và lưu QA riêng|18 jobs lịch sử
CHARACTER|scene/full_sets.py|Đổi màu và tóc toàn cục làm sai nhận dạng|Khóa style_actor theo vai và tên riêng, kiểm lại gần và xa|R01 EXTERIOR_REPAIR_NOTES, RC030
EXPRESSION|scene/full_story.py|Tên ảnh sad và angry ngược ý mày mắt|Chuyển nghĩa ở FACE_FILE_FOR_MEANING, không ghi đè ảnh|R01 PREVIEW_REPAIR_REVISION_NOTES, xem bảng mặt
POSE|production/PREVIEW_NATIVE_REPAIR_V5.md|Cánh tay dừng ngang vai, quỳ sai sàn|Dùng joint matrix, root.ground, đo lại khi đổi tỷ lệ|F1423, RC030
INTERACTION|production/INTERIOR_REPAIR_NOTES.md|Vật bị nhân đôi giữa tĩnh và động|Gắn một nguồn transform, đo điểm tựa theo chuyển động chủ|F1720, F2310
PROPS|scene/baker_scene_notes.md|Đổi pivot làm lệch điểm va chạm|Giữ gốc đáy, tách vật sau tác động, kiểm ba thời điểm|Baker 192 frame thiết kế
ENVIRONMENT|production/EXTERIOR_REPAIR_NOTES.md|Mặt tiền phẳng và thiếu nền lộ ở góc rộng|Nhà đủ chiều sâu, đất và đồi phủ xa, kiểm frustum|RC061/112
ENVIRONMENT|scene/full_interior_sets.py|Giá đỡ lệch mặt bàn và cửa sổ thiếu cảnh|Dùng support thật, phòng có trần, ngoại cảnh qua cửa|RC023/77, RC019/49
PROPS|production/POOL_SOURCE_FIT_REPAIR.md|Tên asset đúng nhưng hình học sai|Kiểm thumbnail, mesh và kích thước rồi mới fit|Bể và 192 tam giác phao ở V7
CAMERA|production/PREVIEW_REPAIR_REVISION_NOTES.md|Đảo góc qua ±180 độ hoặc lọt vật chắn|Đi cung ngắn, kiểm đường nhìn và biên ở cả hai đầu|F2271, RC015/46
LIGHTING|scene/lighting_v8.py|Tăng sáng làm cháy mặt khi key sai hướng|Tách profile nội ngoại và cân fill, giữ bóng tiếp xúc|R01 F3832, RC030/9
VFX|scene/climax_water_v8.py|Nguồn và đích nước sinh độc lập|Dùng một kênh tiến độ cho vật, nước và reset|R01 gate3a, RC019/49
MOTION|scene/render_r01.py|Tích lũy delta khiến render ngẫu nhiên sai|Đánh giá khả năng truy cập từng frame, truyền lỗi ra ngoài|R01 RUNNER_INTERFACE, kiểm 55 file
QA|production/V8_QA_LOG.md|PNG tồn tại sau crash không chứng minh hợp lệ|Bắt buộc mã thoát, receipt và checksum, tách kiểm hình|48742161802 có 132 PNG và 131 receipt
RENDER|production/R01_V8_QA_GATE3A.md|Nhân thời gian khung đầu làm sai dự báo|Tách setup, first và steady-state cùng preset|Pool V8 69.460 xuống 46.932 s. Loại ca exit139
RENDER|production/RUNNER_INTERFACE.md|Khoảng frame và attempt dễ trộn phiên bản|Khóa cây, bake, cài đặt và checksum từng phần|V2 r02_request, rewind/control.py
AUDIO|production/R01_V8_PLAN.md|Metadata âm thanh không bảo đảm nhịp và giọng|Giữ stems, kiểm câu đủ thời lượng và nghe trực tiếp|R02 20s chỉ diagnostic, 50824484336 92 câu
INTERACTION|../roblox_master_v2/build_pilot.py|Hai anchor trùng vẫn có thể xuyên mesh|Kiểm mesh tại mốc tiếp xúc và động tác nối|R02 chuyển vị carry 1.02952 xuống 0.19998
STORY|production/REPAIR_PREVIEW_PLAN_V2.md|Áp nguyên giới hạn lịch sử sang phim mới|Chỉ tái dùng kỹ thuật, giữ quy tắc riêng cho từng phim|480s độc lập, 91 shot
RENDER|../rewind/runtime.sh|Máy cài gói thất bại khi nguồn Microsoft trả 403|Giới hạn danh sách apt ở nguồn Ubuntu trên runner|50824975157 job 156857206522 và 50825521276 RC019
MOTION|../rewind/bake.py|Hai tuyến cắt nhau ở RC067, khoảng cách gốc 0.13|Tách làn chạy, lấy cùng drive cho reset, so khoảng cách gốc|50825650085 và 50826361207
CAMERA|../rewind/adapter.py|RC089 ông già che ngăn vali, RC015 máy trong nhà|Đổi mốc người bán và đưa máy ra phía mặt đường|50824975157 RC089 và 50825521276 RC015
AUDIO|../rewind/mix.py|Đổi cả mặt khi nói mất lông mày|Giữ vùng mắt và chỉ thay phần miệng bằng mask UV|50825521276 RC030/9, chưa xác minh toàn bộ chuyển động""".splitlines()
items=[];less=[];knowledge=[]
for i,row in enumerate(rows,1):
 sub,src,cause,fix,proof=row.split('|')
 path=('r01_newspaper/'+src if not src.startswith('../') else src[3:])
 ident='L%02d'%i
 status='verified' if i in (1,3,13,14,19,20) else 'partial'
 scope={1:'Đếm đầu ra',3:'Ánh xạ texture gốc',13:'Nhận diện nguồn engine',14:'Đối chiếu receipt',19:'Khóa tổng thời lượng',20:'Máy chạy lại RC019'}.get(i,'Cần kiểm chuyển động và độ phù hợp theo shot')
 rollback='Trở về tham chiếu 206ecbf trong worktree mới, chỉ phục hồi adapter chịu ảnh hưởng. Không ghi đè baseline.'
 risk='Thay rig, set, tham số hoặc thời điểm có thể làm sai kết quả. Kiểm lại cùng kiểu cảnh.'
 items.append(dict(id=ident,subsystem=sub,path=path,dependencies=['roblox_master_v2/r02_request.json','r01_newspaper/production/author_source_lock.json'],status=status,evidence=proof,scope=scope,parameters=fix,limitation=risk))
 less.append(f'|{ident} {sub}|{cause}|{fix}|{proof}|{status}|')
 knowledge.append(f'{ident} {sub} [{status}]\n{cause}. {fix}.\n{proof}. {scope}.\n{path}')
(out/'LESSONS_LEARNED.md').write_text('# Từ R01 đến Chiếc đồng hồ quay ngược\n\n'+risk+' '+rollback+'\n\n|Mã|Triệu chứng và nguyên nhân|Cách sửa hoặc đề phòng|Kiểm chứng|Phạm vi|\n|---|---|---|---|---|\n'+'\n'.join(less)+'\n\nCác mốc V7 b8950a5, rebuild 7f89150, V8 3384988 và nhánh tối ưu 79ee0c9 chỉ dùng để đọc lịch sử. Không áp dụng QA cũ và không render lại R01. Xem giới hạn riêng trong TECHNIQUE_REGISTRY.json.\n')
(out/'TECHNIQUE_REGISTRY.json').write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n')
(out/'PRODUCTION_KNOWLEDGE_MASTER.txt').write_text('\n\n'.join(knowledge)+'\n')
