"""Evidence-linked agent visual annotations; scores are authored judgments, not VBench outputs.
Regenerates reviews.json from the fixed v1 annotations below. Original videos remain unchanged.
"""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
AXES=['image_quality','subject_geometry','sampled_temporal_consistency','physical_plausibility','visual_prompt_adherence']


def evidence(frames, text, kind='observation', severity='minor'):
    return dict(frames=frames,times_s=[round(f/24,3) for f in frames],text=text,kind=kind,severity=severity)


def check(requirement,status,refs,critical=False,modality='visual'):
    return dict(requirement=requirement,status=status,evidence_indices=refs,critical=critical,modality=modality)


def row(sid,scores,verdict,summary,ev,checks,action,confidence='medium'):
    return dict(id=sid,scores_1_to_5=dict(zip(AXES,scores)),visual_disposition=verdict,summary=summary,evidence=ev,checks=checks,next_action=action,confidence=confidence,
                review_type='agent_visual_review_of_timestamped_frames',audio_semantics_status='not_auditioned',av_sync_status='not_measured',full_delivery_accepted=False)


def main():
    rows=[
      row('00_baseline_tea',[5,5,4,4,4],'visual_candidate',
        '杯体与茶壶稳定，茶流和液位变化连贯；原生音频很轻，仍需音效与同步复核。',[
          evidence([0,8,24,64,123],'空杯开始，0.33秒后出现连续茶流，随后液位上升；壶嘴、杯把和背景保持。'),
          evidence([96,123],'末段仍持续倒茶，没有独立的收壶/杯壶碰撞画面；不能据此认定结尾陶瓷声同步。','limitation')],
        [check('白茶壶向玻璃杯连续倒茶','pass',[0],True),check('茶流连接壶嘴且杯内液位上升','pass',[0],True),check('温暖窗光与浅景深','pass',[0]),check('倒茶声及结尾陶瓷声的语义与同步','unknown',[1],False,'audio_visual')],
        '可作为画面基准；保留原音备份，试听后再决定增益或重做倒茶音效。'),
      row('01_reference_host',[4,4,4,4,4],'visual_candidate',
        '参考人物的发型、服装、房间和可见面部特征保持；双模型ASR均识别出指定中文，但口型同步尚未验证。',[
          evidence([0,24,48,88,123],'全片抽样保持同一外观与白色上衣、室内背景；表情有变化，结尾闭口微笑。'),
          evidence([44,56,96,123],'可见眨眼和嘴形变化；这些静帧不能判断音素级同步。','limitation'),
          evidence([0,123],'base与small的无台词提示ASR均识别“大家好，欢迎来到我的频道”，去标点后字符匹配。','asr')],
        [check('保留首帧人物外观、衣服与房间','pass',[0],True),check('微笑、眨眼和自然闭口结尾','pass',[0,1]),check('指定中文只说一次','pass_asr',[2],True,'audio'),check('逐音素口型跟随中文','unknown',[1],True,'audio_visual')],
        '优先做人声与口型同步验收；ASR确认文本不代表声音自然度、声线或口型已合格。'),
      row('02_barista_latte',[5,4,4,4,4],'visual_candidate',
        '倒奶和收壶过程连贯，末帧可辨认倾斜的心形拉花；杯身出现额外标记。',[
          evidence([8,32,72,112,123],'奶流持续进入杯中，约4.8秒后收壶；末帧原尺寸检查能看到双叶瓣与尖端的心形装饰。'),
          evidence([0,123],'杯身存在文字/徽记样标记，违背无标记要求；不把它识别成具体品牌。','defect')],
        [check('双手稳定持杯、奶流连贯','pass',[0],True),check('完成一个心形图案','pass',[0],True),check('无文字或标志','fail',[1]),check('倒奶声与杯碰声准确同步','unknown',[],False,'audio_visual')],
        '画面可入候选；若必须无品牌，重生成纯色无字杯，或另做授权的局部修整。','medium_high'),
      row('03_violinist',[5,4,4,4,4],'visual_candidate',
        '人物、琴身与服装稳定，拉弓往复可见；尚不能判断音符与弓向的准确对应。',[
          evidence([0,32,64,92,123],'右手拉弓方向和位置随时间变化，左手始终位于琴颈；人物与乐器没有明显抽样形变。'),
          evidence([32,64,92],'指尖按弦和弓毛接触的精细位置在480p下不够清楚；未做逐音符音画测量。','limitation')],
        [check('蓝衣成年小提琴手、双手可见','pass',[0]),check('右手往复运弓','pass',[0],True),check('按弦与真实音符/弓向对应','unknown',[1],True,'audio_visual')],
        '可展示人物与乐器的视觉效果；作为演奏视频前需由懂乐器者复核接触、换弓和声音。'),
      row('04_potter',[5,4,4,4,3],'needs_revision',
        '湿黏土和旋转转盘可信，手部接触连续；碗沿被明显抬高这一指定动作不充分。',[
          evidence([0,32,64,96,123],'碗保持对称，轮盘纹理变化及湿手接触可见；碗沿高度在整段中变化很小。'),
          evidence([108,123],'上侧手末段移离，镜头更像修整既有碗而不是抬升碗沿。','defect')],
        [check('单个对称湿黏土碗与旋转轮盘','pass',[0],True),check('双手抬高并抹平碗沿','partial',[0,1],True),check('陶轮、湿泥与滴水声','unknown',[],False,'audio')],
        '简化为一个清楚动作：固定镜头，碗沿从较低位置升高约2厘米；不同时要求多种微动作。'),
      row('05_dancer',[4,4,4,4,3],'needs_revision',
        '换步、转身与结尾定格均存在；约3.3–4.5秒更接近完整转身，未严格停在半转位置。',[
          evidence([0,24,48,72],'两脚与红衣主体保持，换步和抬臂可见；不是只有静态站姿。'),
          evidence([80,92,96,104,108,123],'由正面转为背面再回到正面，末段站稳；动作幅度超过指定的半转。','defect'),
          evidence([0,123],'红衣上可见标记，和统一的无logo要求不完全一致。','defect')],
        [check('全身、红夹克和白鞋','pass',[0]),check('换步→转身→平衡定格','pass',[0,1],True),check('严格半转而非一整圈','partial',[1],True),check('无logo','fail',[2]),check('节拍/鞋声同步','unknown',[],False,'audio_visual')],
        '若要精确动作，明确“转180度后背向镜头停住，不再转回”；当前片可作一般舞蹈展示。','medium_high'),
      row('06_chef_egg',[4,4,4,4,3],'needs_revision',
        '落蛋液过程和单个蛋黄可见；开头拿放动作多，双手遮挡了清晰分壳过程。未证实出现第二个蛋黄。',[
          evidence([4,12,20,28],'开头在碗沿附近触碰后又移手拿取，动作准备较绕。','defect'),
          evidence([84,88,96,104,108,123],'约3.6秒后蛋液落入碗；原尺寸108及123帧可见一个隆起蛋黄和周围液体，不足以支持“两蛋黄”结论。'),
          evidence([32,64,88],'蛋壳大部分被双手遮住，无法确认两半壳清楚分离。','limitation')],
        [check('敲击→分壳→蛋液落碗的清楚单次动作','partial',[0,1,2],True),check('单个可见蛋黄落入玻璃碗','pass',[1],True),check('蛋壳两半明确可辨','unknown',[2]),check('壳裂声与落蛋液声同步','unknown',[],False,'audio_visual')],
        '重拍式提示：一开始蛋已在碗上方，先完整露出两半壳再落液，缩短准备段；不因三帧中的折射推断蛋黄复制。'),
      row('07_watchmaker',[4,4,4,None,3],'needs_verification',
        '可看到镊子夹着小零件靠近表芯；末段仍停在接触位置，是否放开并正确落位证据不足。音频极轻。',[
          evidence([0,24,48,80,123],'初帧镊尖可见小金色零件，随后下降至机芯；末帧镊子仍接触表面。'),
          evidence([80,123],'没有清楚的松开、退出镊子和齿轮留在座中的完整闭环；不能按“精密装配通过”处理。','limitation')],
        [check('钟表匠、放大镜与镊子','pass',[0]),check('小齿轮进入座孔并释放','unknown',[1],True),check('安放后齿轮正确落位','unknown',[1],True),check('金属点击与滴答声可听且匹配','unknown',[],False,'audio_visual')],
        '优先加大机芯特写并拍到镊子退出；试听约−63.4 LUFS原音，若只有噪声，单独重做音效。'),
      row('08_rain_umbrella',[4,4,4,4,4],'visual_candidate',
        '蓝伞展开、抬至头顶及人物抬头微笑构成清楚动作；展开时手部被伞遮挡。',[
          evidence([0,8,16,32,48,80,123],'伞面由皱折到撑开并上移，约2秒后人物露出，随后抬头微笑。'),
          evidence([8,16,32],'伞骨和握柄的细节受遮挡，不能确认机构工程上完全正确。','limitation')],
        [check('米色风衣、蓝色伞、雨街','pass',[0]),check('开伞→举到头顶→微笑','pass',[0],True),check('展开机构及手指精细正确','unknown',[1]),check('雨声与伞面弹开声同步','unknown',[],False,'audio_visual')],
        '可入视觉候选；保留开伞全程，试听确认伞面弹开的瞬态位置。'),
      row('09_astronaut_greenhouse',[5,4,4,4,4],'visual_candidate',
        '白色宇航服、头盔面孔和温室稳定，手套托住藤上的番茄；服装有额外徽记。',[
          evidence([0,48,80,123],'手套从靠近番茄到托转，末帧原尺寸仍能看到番茄附近的绿色枝梗；未见明确采摘脱落。'),
          evidence([0,123],'服装胸肩部有徽记/符号，未满足无logo式标记的严格要求。','defect')],
        [check('白宇航服、温室及窗外地球','pass',[0]),check('手套转看仍在藤上的番茄','pass',[0],True),check('无额外标志','fail',[1]),check('通风、叶声、伺服声语义','unknown',[],False,'audio')],
        '画面候选；若标记不可接受，明确无徽章纯白工作服，并保持果梗全程可见。'),
      row('10_librarian_robot',[4,4,4,4,4],'visual_candidate',
        '单本红书交接顺序清楚：机器人先接住，人后松手。末段倾斜但未明显穿透。',[
          evidence([0,32,48,80,100,108,123],'人持书靠近，两夹爪接触后仍有人手支撑；约4.5秒人手退出，机器人继续持书。'),
          evidence([108,123],'交接后书本上翘较大，夹持受力是否稳定仍应在原视频中复核。','limitation')],
        [check('人和机器人、单本红书','pass',[0]),check('机器人双爪接住后人再释放','pass',[0],True),check('书体尺寸与数量保持','pass',[0]),check('机械声、确认提示音匹配','unknown',[],False,'audio_visual')],
        '优先作为双主体交互样本；音频较响，试听后再与其他片统一交付响度。','medium_high'),
      row('11_juice_ice',[5,4,4,4,4],'visual_candidate',
        '两冰块入杯、飞溅及回落平息完整；初始液位高于半杯，部分水滴落到杯外。未证实液体凭空大量增加。',[
          evidence([0,16,20,24,36,56,88,123],'两枚冰块先后进入，约1.0–2.3秒飞溅后逐步平息；首尾液位没有足够证据支持大量异常增液。'),
          evidence([0,52,123],'初始高于严格半杯，桌面出现落下的液滴；与“液滴全落回杯中”的字面要求有偏差。','defect')],
        [check('两枚冰块落入橙汁','pass',[0],True),check('短暂飞溅后液面平息','pass',[0],True),check('初始半杯、液滴回杯','partial',[1]),check('冰响和飞溅声与事件同步','unknown',[],False,'audio_visual')],
        '可作液体视觉样本；若测体积守恒，固定杯位并明确标注初始液位，避免仅凭飞溅最高点判断增液。','medium_high'),
      row('12_mechanical_gears',[5,4,4,None,4],'needs_verification',
        '金属细节和齿轮外观稳定，可见旋转与振荡；真实啮合、齿数转速比未得到验证。',[
          evidence([0,20,40,64,88,108,123],'轮辐角度和摆轮位置持续变化，主体结构未在抽样中散架。'),
          evidence([20,40,64,88],'运动较快且有景深遮挡，抽样混叠会影响转向判断；没有逐齿追踪，物理项保持未知。','limitation')],
        [check('金属机芯、连续旋转和摆轮振荡','pass',[0],True),check('轴心固定、齿轮不脱落','pass',[0]),check('实际啮合和转速比正确','unknown',[1],True),check('滴答与摆轮同频','unknown',[],False,'audio_visual')],
        '可作机械质感素材，不能当结构/力学演示；应慢速近拍两枚已知齿数的相邻齿轮。'),
      row('13_origami_crane',[5,5,4,4,5],'visual_candidate',
        '纸鹤保持折痕和身体形状，翅膀有可辨认的抬升、落下周期，符合指定风格化动画。',[
          evidence([0,16,28,44,64,80,108,123],'左翼从低位抬起，随后落回；右侧翼/尾部也有轻微配合，主体稍向前倾。'),
          evidence([0,28,80,123],'保持同一纸鹤和柔和桌面阴影，没有新增肢体；以纸偶动画内部一致性评估，不要求真实鸟类飞行。')],
        [check('单个白色折纸鹤、折痕保持','pass',[1],True),check('抬翼→落翼一次并轻微前倾','pass',[0],True),check('手工纸偶风格一致','pass',[1]),check('纸响与轻敲声匹配','unknown',[],False,'audio_visual')],
        '优先视觉候选；三帧会漏掉翼尖的峰值，后续回归保留约1.2秒和3.3秒证据。','medium_high'),
      row('14_robot_towel',[5,4,4,3,3],'needs_revision',
        '抓取、折叠与释放清楚；两侧向中间合拢的轨迹更明显，未充分证明严格对半和边缘对齐。',[
          evidence([0,24,36,52,64,100,112,123],'双爪提起两侧，毛巾形成U形后两边内合，最后落桌并退出。'),
          evidence([48,64,80],'叠层与边缘有错位，折叠路径较像双侧合拢；不能把“出现折叠结果”直接等同“对半折好”。','defect')],
        [check('单条红毛巾、双爪抓取及释放','pass',[0],True),check('严格对半折叠并对齐边缘','partial',[1],True),check('结构/布料保持连续','pass',[0]),check('布料与电机音同步','unknown',[],False,'audio_visual')],
        '改为一侧两角移到另一侧对应两角；镜头正俯拍并让纹理标记可追踪。'),
      row('15_dog_ball',[5,4,4,4,3],'needs_revision',
        '球飞来、狗接住及持续持球成功；约3秒后坐下，违背站立结尾。',[
          evidence([4,12,20,24,48],'单球从画外飞来，约1秒到嘴边并被叼住，随后没有明显复制或丢球。'),
          evidence([68,76,88,123],'后腿弯曲并坐到草地，末段持续坐姿，而提示要求站立。','defect','major')],
        [check('同一狗、单球、接球并保持','pass',[0],True),check('快乐站立并摇尾结束','fail',[1],True),check('四肢接地与毛发稳定','pass',[0,1]),check('脚步、接球、喘气和鸟声','unknown',[],False,'audio')],
        '若站立是硬约束须重生成，明确“保持四脚站立，禁止坐下”；作为普通接球片可剪在2.7秒前。','medium_high'),
      row('16_hummingbird',[5,4,4,4,4],'visual_candidate',
        '悬停、靠近花和退回过程清楚，主体与花朵稳定；喙在花内的深度和高速翼相位未严格验证。',[
          evidence([0,24,36,48,64,84,123],'鸟从花右侧靠近，喙接近花的中央/花蕊附近，随后退回继续悬停；花形保持。'),
          evidence([36,48,64],'高速翅膀具有模糊/相位变化；24fps不能检验真实振翅频率，喙是否进入花筒也不够明确。','limitation')],
        [check('单只蜂鸟、红花与悬停','pass',[0],True),check('靠近接触花后退回悬停','pass',[0],True),check('喙确实深入花筒','unknown',[1]),check('真实翅频及嗡鸣同步','unknown',[1],False,'audio_visual')],
        '可作自然题材视觉候选；音轨偏轻，先试听；若要生物学准确，单独设计喙入花筒的侧面镜头。'),
      row('17_sailboat',[5,4,4,4,2],'needs_revision',
        '船体、水面和尾流连贯；生成了两片帆，船尾/座舱还有人物样小形体，不符合单帆与无人要求。',[
          evidence([0,40,80,123],'稳定船体在海浪上行驶，尾流与反射可见，平行跟拍感成立。'),
          evidence([80,123],'原尺寸可辨主帆与前帆两片帆；尾部/座舱有疑似人物，人物身份细节不可辨。','defect','major')],
        [check('白船、海面、浪与尾流','pass',[0],True),check('仅一片帆','fail',[1],True),check('无人可见','partial',[1],True),check('风帆与水声','unknown',[],False,'audio')],
        '使用明确单帆小艇/无人模型艇，并写明没有前帆和船员；不能因海景漂亮判完整遵循。','medium_high'),
      row('18_miniature_train',[5,4,4,4,4],'visual_candidate',
        '微缩风格、雪景暖窗、火车沿轨道行驶和蒸汽持续，整体较完整。轮轴与真实速度比未量测。',[
          evidence([0,28,56,84,108,123],'火车穿过前景树木遮挡，后续车厢跟随，蒸汽、灯光和村落风格保持。'),
          evidence([56,84,108],'轮组较小且被连杆遮住，不能宣称已验证无打滑或真实连杆机构。','limitation')],
        [check('手工微缩雪村、暖窗与蒸汽火车','pass',[0]),check('列车前进且车厢跟随','pass',[0],True),check('轮轴速度与行进距离严格匹配','unknown',[1]),check('轮声、汽声和短哨声','unknown',[],False,'audio')],
        '优先作为环境/微缩风格展示；若做机械测评，需独立的轮组特写。'),
      row('19_newton_cradle',[5,5,3,1,2],'core_failure',
        '五球与反射保持得好，但左球多次独自往复后才出现右球摆出，核心碰撞传递不可信。',[
          evidence([0,8,20,32,40,52,64],'左端在约0.33–2.67秒反复远离/回到球列，右端在这些抽样中基本不作对应摆出。','defect','critical'),
          evidence([76,80,92,104,112],'约3.17秒右端才开始明显摆出，并重复右侧摆动；两端轮流交换的因果链没有成立。','defect','critical'),
          evidence([0,56,64,80,123],'五球数量、框架和可见吊线基本保持；画面稳定并不代表动量传递正确。')],
        [check('恰好五球、同一框架','pass',[2],True),check('左球入射后立即右球摆出','fail',[0,1],True),check('右球返回后左球再次摆出','fail',[0,1],True),check('金属碰撞声与真实接触时刻匹配','unknown',[],True,'audio_visual')],
        '作为物理演示应判失败并重生成；将任务限制为一次碰撞、固定机位和明确初始左球偏转。','high'),
      row('20_rain_car',[5,4,3,4,3],'needs_revision',
        '轮胎过水洼与侧向水花可见；约2秒后车近乎停在画面中，背景存在文字样招牌。',[
          evidence([0,16,28,36,44],'车辆进入画面并经过水洼，约1.2–1.8秒有清楚侧向飞溅。'),
          evidence([52,76,100,123],'后半段车体相对同一街景的位置变化很小，未继续驶过镜头；不能将后段微小像素变化当完成行驶。','defect','major'),
          evidence([0,52,123],'背景招牌含文字样图案，未满足只要抽象霓虹、不要可读标志的要求。','defect')],
        [check('单辆车、湿地反光、过浅水洼','pass',[0],True),check('持续慢驶并经过镜头','partial',[1],True),check('无可读招牌','partial',[2]),check('水花声与轮胎入水同步','unknown',[],False,'audio_visual')],
        '明确“始终向右前进并在结尾驶出画面，不减速停车”；可保留现有前1.8秒作短素材。','medium_high'),
    ]
    protocol=dict(version='H3-local-eval-v1.0',scope='20 batch outputs plus one baseline; no benchmark-level model ranking',reviewer='Codex agent, one evaluator',axes=[dict(id=k,label=v,weight=w) for k,v,w in zip(AXES,['单帧观感','主体与几何','抽样时序一致性','可见物理可信度','视觉提示词遵循'],[15,20,20,20,25])],score_anchors={'1':'严重错误，目标能力基本失败','2':'主要缺陷，妨碍目标任务','3':'部分达到，有明显偏差','4':'大体达到，存在轻微问题或精细证据限制','5':'在本次观察覆盖中表现充分；不代表全帧无缺陷'},unknown_policy='Use null/unknown, never substitute zero or an assumed pass; no total when an axis is unknown.',total_formula='sum(weight * (score - 1) / 4), range 0..100; a local subjective index, not VBench, MOS, calibrated probability, or publication acceptance.',gates='Technical failure or critical causal failure overrides any mean. visual_candidate requires no unresolved visual core failure and visual_prompt_adherence>=4. needs_revision has a visible instruction deviation; needs_verification has an unresolved visual core capability; core_failure has demonstrated critical failure. Every full_delivery_accepted remains false until relevant audio/AV review is complete.',sampling='All 124 frames decoded and tested per file; semantic review uses 32 timestamped frames at indices 0,4,...120,123. Selected full-resolution frames reviewed. This is not real-time full-clip human viewing or exhaustive per-frame semantic labeling.',audio='Local full-track PCM/loudness diagnostics for all21; offline base+small Whisper ASR on reference speech only. No listening panel, source-type classifier, musical/originality judgment, SyncNet, or perceptual AV synchronization run.',limitations=['One seed per scene, mixed aspect ratios and I2V/T2V; cannot estimate model success probability or diversity.','Author chosen prompts and single unblinded agent review; descriptive sample results, not independent human MOS.','No reference ground-truth video or baseline model; do not compute PSNR/SSIM/FVD as if they gave a valid generation ranking.','24fps and 0.167s semantic sample spacing can miss fast defects; gear direction/wing frequency can alias.','Appearance comparison is against the supplied reference depiction, not real-world identity verification.'])
    sources=[
      dict(title='VBench (CVPR 2024), official repository',url='https://github.com/Vchitect/VBench',used_for='按多个维度区分视觉质量、时序与条件一致性；本地评分不复刻其分数。'),
      dict(title='VBench-2.0, official methods and custom-input limits',url='https://github.com/Vchitect/VBench/blob/master/VBench-2.0/README.md',used_for='把人物、常识、控制和物理分开；官方只对部分维度开放自定义提示，不能把本20场景冒充完整榜单。'),
      dict(title='AVGen-Bench, Microsoft official repository',url='https://github.com/microsoft/AVGen-Bench',used_for='音质、语义、声画同步、语音/口型分开；此处没有运行其模型评估流水线。'),
      dict(title='Beyond FVD (ICLR 2025)',url='https://arxiv.org/abs/2410.05203',used_for='FVD在时序敏感性和估计样本量方面有局限；本小样本不计算分布分数。'),
      dict(title='FFmpeg filters documentation',url='https://ffmpeg.org/ffmpeg-filters.html',used_for='ebur128的综合响度与峰值诊断；不把LUFS当语义或音画同步指标。'),
      dict(title='faster-whisper, SYSTRAN official implementation',url='https://github.com/SYSTRAN/faster-whisper',used_for='离线CPU int8 ASR；两次识别不独立，也不能排除识别器共同误差。')
    ]
    (ROOT/'protocol.json').write_text(json.dumps(protocol,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'sources.json').write_text(json.dumps(dict(retrieved_date='2026-11-01',sources=sources),ensure_ascii=False,indent=2)+'\n')
    (ROOT/'reviews.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    print('Authored',len(rows),'reviews')


if __name__=='__main__': main()
