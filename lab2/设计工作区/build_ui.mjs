import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// 同一组原生图形同时生成 SVG 与 diagrams.net mxGraph，所有文字和控件可编辑。
const here=path.dirname(fileURLToPath(import.meta.url));
const out=path.resolve(here,'../实验2_241220152_严书珩/UI界面');
fs.mkdirSync(out,{recursive:true});
const C={bg:'#F3F6FB',ink:'#172B4D',muted:'#62738C',line:'#DCE4EE',blue:'#315DE0',pale:'#ECF1FF',nav:'#142744',navMuted:'#9EB1CF',green:'#078472',greenBg:'#E6F6F1',orange:'#AA600A',orangeBg:'#FFF3DE',red:'#BC3D4B',redBg:'#FCECEF',white:'#FFFFFF'};
const pages=[];let p;
function page(id,name,role='participant',active='',subtitle=''){p={id,name,w:1440,h:1040,els:[]};pages.push(p);shell(role,active,name,subtitle);return p;}
function rect(x,y,w,h,fill=C.white,stroke='none',r=0){p.els.push({type:'rect',x,y,w,h,fill,stroke,r});}
function text(x,y,w,str,size=16,color=C.ink,bold=false,align='left'){const lines=String(str).split('\n');p.els.push({type:'text',x,y,w,h:lines.length*size*1.5+4,lines,size,color,bold,align});}
function line(x,y,w,color=C.line){rect(x,y,w,1,color);}
function pill(x,y,w,str,color=C.blue,bg=C.pale){rect(x,y,w,30,bg,'none',15);text(x,y+3,w,str,14,color,true,'center');}
function btn(x,y,w,str,kind='primary',h=44){const fills={primary:C.blue,secondary:C.white,danger:C.red,disabled:'#E8EDF4'};rect(x,y,w,h,fills[kind],kind==='secondary'?C.line:'none',8);text(x,y+(h-25)/2,w,str,16,kind==='primary'||kind==='danger'?C.white:kind==='disabled'?'#8B98AA':C.ink,true,'center');}
function card(x,y,w,h){rect(x,y,w,h,C.white,C.line,12);}
function title(x,y,w,str,sub=''){text(x,y,w,str,22,C.ink,true);if(sub)text(x,y+36,w,sub,15,C.muted);}
function field(x,y,w,label,value,options={}){text(x,y,w,label,15,C.muted);rect(x,y+28,w,46,options.disabled?'#F2F5F9':C.white,options.error?C.red:C.line,7);text(x+14,y+38,w-28,value,16,options.muted?C.muted:C.ink);if(options.hint)text(x,y+80,w,options.hint,13,options.error?C.red:C.muted);}
function note(x,y,w,str,type='blue',h=56){const colors=type==='orange'?[C.orangeBg,C.orange]:type==='green'?[C.greenBg,C.green]:type==='red'?[C.redBg,C.red]:[C.pale,C.blue];rect(x,y,w,h,colors[0],'none',8);text(x+18,y+14,w-36,str,15,colors[1]);}
function table(x,y,width,cols,rows,rowH=60){rect(x,y,width,44,'#F3F6FB','none',6);let xx=x;cols.forEach(c=>{text(xx+14,y+11,c[1]-22,c[0],14,C.muted,true);xx+=c[1];});rows.forEach((r,i)=>{const yy=y+44+i*rowH;line(x,yy+rowH-1,width);let xx=x;r.forEach((v,j)=>{const cell=typeof v==='object'?v:{text:v};text(xx+14,yy+17,cols[j][1]-22,cell.text,cell.size||15,cell.color||C.ink,cell.bold||false);xx+=cols[j][1];});});}
function tab(x,y,w,labels,selected=0){labels.forEach((v,i)=>{const xx=x+i*w;text(xx,y,w,v,16,i===selected?C.blue:C.muted,i===selected,'center');if(i===selected)rect(xx+16,y+34,w-32,3,C.blue);});}
function shell(role,active,name,subtitle){rect(0,0,p.w,p.h,C.bg);rect(0,0,224,p.h,C.nav);rect(28,31,34,34,C.blue,'none',9);text(28,34,34,'聚',21,C.white,true,'center');text(74,30,130,'聚场',25,C.white,true);text(28,82,170,'让每一次相聚井然有序',12,C.navMuted);const names=role==='participant'?['发现活动','我的票夹','候补与消息']:role==='admin'?['审核工作台','活动管理','名单与统计','操作日志']:['组织认证','活动管理','检票授权','名单与统计','取消处置','操作日志'];text(28,140,170,role==='participant'?'参与者空间':role==='admin'?'平台管理':'组织者工作台',13,C.navMuted,true);names.forEach((n,i)=>{const y=184+i*56;if(n===active)rect(16,y-8,192,44,'#27446D','none',8);rect(30,y+5,12,12,n===active?'#89ADFF':'#708BAF','none',3);text(55,y,148,n,16,n===active?C.white:'#B8C6DC',n===active);});line(24,926,176,'#304664');text(28,949,176,'聚场  /  活动票务平台',13,C.navMuted);text(28,978,176,'原型 · 虚构演示数据',12,C.navMuted);rect(224,0,1216,80,C.white);line(224,79,1216);text(264,27,600,role==='participant'?'探索  /  校园与城市':role==='admin'?'平台管理  /  工作空间':'星河创客社  /  工作空间',16,C.muted);pill(1128,25,96,role==='participant'?'参与者':role==='admin'?'管理员':'组织者');text(1242,28,160,role==='participant'?'林同学  ⌄':role==='admin'?'平台管理员  ⌄':'星河创客社  ⌄',15,C.ink,true);text(264,112,1088,name,30,C.ink,true);if(subtitle)text(264,158,1100,subtitle,16,C.muted);}
function stat(x,y,w,label,value,sub,color=C.blue){card(x,y,w,122);text(x+20,y+17,w-40,label,15,C.muted);text(x+20,y+44,w-40,String(value),32,color,true);text(x+20,y+92,w-40,sub,13,C.muted);}
function eventArt(x,y,w,h,tone=C.blue){rect(x,y,w,h,tone,'none',10);rect(x+w*.65,y+20,w*.21,h-40,'#47638D','none',12);rect(x+w*.52,y+h*.25,w*.15,h*.6,'#5976A0','none',10);rect(x+26,y+26,62,5,'#BFD0EC','none',2);text(x+26,y+h-61,w-52,'MEET  ·  MAKE  ·  SHARE',13,C.white,true);}
function qr(x,y,size=110){rect(x,y,size,size,C.white,C.line,6);const s=(size-16)/21;for(let row=0;row<21;row++)for(let col=0;col<21;col++){let on=((row*17+col*13+row*col)%7)<3;for(const [a,b]of [[0,0],[0,14],[14,0]]){if(row>=a&&row<a+7&&col>=b&&col<b+7){const rr=row-a,cc=col-b;on=rr===0||rr===6||cc===0||cc===6||(rr>=2&&rr<=4&&cc>=2&&cc<=4);}}if(on)rect(x+8+col*s,y+8+row*s,s,s,C.nav);}}

page('01','活动查询','participant','发现活动','从一次分享、一场体验开始，找到你感兴趣的相聚。');
rect(264,202,1136,170,C.nav,'none',14);text(296,228,720,'把灵感带到现场',30,C.white,true);text(296,277,720,'冬日设计分享会  ·  12月5日  ·  星河创客社',19,'#BED0F1');pill(296,321,132,'正在报名',C.white,'#315DE0');rect(1116,224,180,126,'#27446D','none',16);text(1116,242,180,'12 / 05',36,C.white,true,'center');text(1116,300,180,'灵感，在这里发生',14,'#BED0F1',false,'center');
card(264,396,1136,142);field(286,414,280,'关键词','设计');field(582,414,220,'地点','全部地点  ⌄');field(818,414,306,'场次日期','2026-12-01 至 12-31');btn(1144,442,106,'筛选');btn(1262,442,114,'重置','secondary');text(286,507,500,'☑  仅看可报名活动',14,C.blue);text(264,563,650,'为你找到 3 场活动',18,C.ink,true);text(1118,565,282,'最近场次优先  ·  每页20条',14,C.muted,false,'right');
for(const [i,name,date,loc,price,tone]of [[0,'冬日设计分享会','12月05日 14:00','创新中心 · 多功能厅','¥ 29 起',C.blue],[1,'校园声音采集计划','12月12日 09:30','大学生活动中心','免费','#147B78'],[2,'纸上城市 · 创作沙龙','12月19日 14:00','图书馆 · 共创空间','¥ 19 起','#8062C3']]){const x=264+i*386;card(x,606,364,330);eventArt(x+16,622,332,130,tone);text(x+20,772,324,name,21,C.ink,true);text(x+20,814,324,date+'  ·  '+loc,14,C.muted);text(x+20,856,160,price,23,C.blue,true);btn(x+216,862,128,'查看详情','secondary');}
text(264,970,500,'第 1 页，共 1 页',14,C.muted);btn(1304,958,96,'下一页','disabled',38);

page('02','冬日设计分享会','participant','发现活动','星河创客社主办  ·  创新中心多功能厅  ·  实名报名');
card(264,202,710,244);eventArt(284,222,210,204);text(284,265,210,'DESIGN\nTOGETHER',24,C.white,true,'center');text(522,225,410,'让想法走出纸面',26,C.ink,true);text(522,274,420,'用真实案例分享设计过程，\n一起讨论作品、灵感与协作。',18,C.muted);pill(522,359,110,'线下分享');pill(648,359,110,'正在报名',C.green,C.greenBg);
card(998,202,402,244);title(1022,225,350,'报名须知');text(1022,275,350,'报名截止：12月04日 18:00\n每人每场限购 1 个名额\n本场各票种合并计算限购\n截止前、未验票可申请退票',16,C.muted);text(1022,401,350,'模拟支付，全额模拟退款',14,C.blue);
card(264,470,1136,430);title(288,493,1080,'选择场次与票种');rect(288,550,1088,64,C.pale,C.blue,8);text(308,565,800,'2026年12月05日  14:00–16:00  /  下午场',19,C.blue,true);pill(1228,566,128,'可报名',C.green,C.greenBg);
table(288,640,1088,[['票种',280],['价格',170],['当前余量',210],['说明',240],['操作',188]],[['体验票','¥ 29.00','12 个名额','分享会 + 交流环节',{text:'选择体验票 →',color:C.blue,bold:true}],['共创票','¥ 59.00','已售罄','分享会 + 材料包',{text:'主动加入候补 →',color:C.blue,bold:true}]],74);
note(288,847,1088,'页面余量仅供参考，提交报名时将重新确认名额和资格。','blue',38);text(264,934,1136,'活动介绍    主办组织    报名规则',16,C.muted);text(264,973,1136,'已售罄时可主动加入候补；符合条件的退回名额将优先递补。',15,C.muted);

page('03','确认报名信息','participant','发现活动','确认场次、票种与实名资料后提交。');
card(264,202,720,684);title(288,227,660,'报名人信息');note(288,275,672,'本活动为实名报名，同一场次跨票种限购 1 个名额。','blue');field(288,362,320,'姓名','林同学');field(640,362,320,'证件类型','居民身份证  ⌄');field(288,466,672,'证件号码','**************2416',{hint:'已填写，确认页仅显示后四位。'});field(288,590,320,'报名账号','lin_demo',{disabled:true});field(640,590,320,'报名数量','1 个名额',{disabled:true});text(288,711,660,'☑  我已核对场次及实名资料，并了解报名与退票规则。',16,C.ink);note(288,757,672,'如本场已有待支付、待核实或退款中报名，仍计入限购额度。','orange',62);
card(1008,202,392,480);title(1032,227,344,'报名明细');text(1032,285,344,'冬日设计分享会',22,C.ink,true);text(1032,331,344,'12月05日 14:00–16:00\n体验票 × 1\n创新中心多功能厅',16,C.muted);line(1032,441,344);text(1032,466,170,'应付金额',16,C.muted);text(1202,456,174,'¥ 29.00',30,C.blue,true,'right');text(1032,517,344,'付费报名占额后需在15分钟内付款，\n且不超过报名截止。',14,C.muted);btn(1032,589,344,'确认并前往模拟支付');note(1008,708,392,'免费票确认成功后直接出票。','green',56);text(264,925,1136,'← 返回场次选择',16,C.blue);

page('04','模拟支付','participant','我的票夹','报名明细 BM202611120128  ·  2026-11-12 14:02:24');
card(264,202,1136,146);pill(288,225,100,'待支付',C.orange,C.orangeBg);text(288,273,740,'冬日设计分享会 · 体验票 × 1',23,C.ink,true);text(1118,223,250,'剩余支付时间',16,C.muted,false,'right');text(1100,253,276,'12:36',40,C.orange,true,'right');
card(264,372,710,492);title(288,398,660,'支付确认');text(288,455,660,'本页演示模拟支付，不扣除真实资金。',17,C.muted);rect(288,506,662,92,C.pale,C.blue,9);text(314,527,590,'●  模拟支付账户',20,C.blue,true);text(314,564,590,'完成支付后，入场凭证将显示在“我的票夹”。',15,C.muted);field(288,635,316,'付款截止','2026-11-12 14:15',{disabled:true});field(626,635,324,'当前报名状态','待支付 · 名额已预占',{disabled:true});btn(288,768,662,'确认模拟支付 ¥ 29.00');
card(998,372,402,492);title(1022,398,354,'明细与进度');text(1022,459,354,'场次  12月05日 14:00–16:00\n地点  创新中心多功能厅\n票种  体验票\n姓名  林同学',17,C.muted);line(1022,599,354);text(1022,622,354,'应付  ¥ 29.00',27,C.ink,true);text(1022,687,354,'确认未付的超时报名会取消。\n支付结果待核实时将保留名额，\n可在票夹查看处理进度。',15,C.muted);btn(1022,782,354,'取消未支付报名','secondary');note(264,894,1136,'正在处理支付结果时请勿重复付款；刷新页面可查询当前进度。','blue');

page('05','我的票夹','participant','我的票夹','集中查看报名、入场凭证与退款进度。');
tab(264,204,155,['全部报名','待支付','待核实','可入场','退款记录']);
card(264,269,742,210);pill(288,290,90,'已报名',C.green,C.greenBg);text(288,337,520,'冬日设计分享会 · 体验票',23,C.ink,true);text(288,382,530,'12月05日 14:00–16:00  /  BM202611120101',15,C.muted);text(288,417,520,'报名截止前且未验票，可申请全额模拟退款。',14,C.muted);btn(838,402,144,'申请退票','secondary');
card(1030,269,370,380);title(1054,291,320,'入场凭证');qr(1131,348,166);text(1054,531,322,'凭证图形示意',13,C.muted,false,'center');text(1054,562,322,'PZ-20261205-0101',16,C.ink,true,'center');text(1054,597,322,'场次期间联网核验，最多使用一次。',13,C.muted,false,'center');
card(264,501,742,148);pill(288,521,90,'待核实',C.orange,C.orangeBg);text(402,525,554,'纸上城市 · 创作沙龙',19,C.ink,true);text(288,570,650,'支付结果正在核实，名额继续保留。尚未签发入场凭证。',15,C.muted);btn(838,591,144,'刷新进度','secondary',38);
card(264,671,1136,270);table(288,693,1088,[['活动 / 报名明细',370],['状态',170],['处理说明',370],['操作',178]],[['城市摄影漫步 / BM112004',{text:'退款中',color:C.orange},'退款失败，继续处理中；凭证不可使用',{text:'查看进度',color:C.blue}],['声音采集计划 / BM112006',{text:'待支付',color:C.orange},'请在 14:15 前完成模拟支付',{text:'继续付款',color:C.blue}],['秋日分享会 / BM101803',{text:'已签到',color:C.green},'2026-10-18 14:12 已使用，不可个人退票','查看记录']],62);text(288,918,1040,'历史状态：已退款 · 已取消 · 已过期，可在筛选中查看。',13,C.muted);

page('06','候补与消息','participant','候补与消息','主动候补，按加入顺序等待符合条件的名额。');
card(264,202,1136,236);pill(288,225,118,'递补待支付',C.orange,C.orangeBg);text(288,278,820,'冬日设计分享会 · 共创票',25,C.ink,true);text(288,326,820,'已为你保留 1 个名额。请在 2026-11-12 14:05 前完成模拟支付。',17,C.muted);text(1112,261,260,'04:18',38,C.orange,true,'right');btn(1178,357,198,'支付 ¥ 59.00');text(288,381,800,'候补递补支付期为5分钟；明确未付超时后将递补下一人。',15,C.orange);
card(264,462,710,354);title(288,485,660,'我的候补');table(288,542,662,[['活动 / 票种',300],['候补状态',160],['操作',202]],[['纸上城市 · 标准票','等待递补',{text:'退出候补',color:C.blue}],['校园声音采集 · 普通票','已递补成功',{text:'查看免费凭证',color:C.blue}],['秋日漫步 · 普通票','已结束','查看记录']],64);text(288,774,662,'等待中的候补不占名额；退出后可在开放期间重新加入。',14,C.muted);
card(998,462,402,354);title(1022,485,354,'最新消息');pill(1022,545,92,'新消息');text(1022,590,354,'你的免费候补已递补成功',18,C.ink,true);text(1022,631,354,'校园声音采集计划\n入场凭证已放入“我的票夹”。\n11月12日 13:42',15,C.muted);line(1022,729,354);text(1022,752,354,'全部标为已读  →',15,C.blue);note(264,847,1136,'只有主动加入候补才进入队列；递补时将再次检查报名时间、资格与场次限购。','blue');

page('07','组织认证','organizer','组织认证','提交组织证明，通过认证后即可提交活动审核。');
card(264,202,1136,132);pill(288,224,100,'待补交',C.orange,C.orangeBg);text(410,227,930,'申请 ORG-20261108-001 · 星河创客社',23,C.ink,true);text(288,282,1068,'审核意见：请补充有效期内的组织证明。补交截止：2026-11-17 18:00。',17,C.orange);
card(264,358,710,546);title(288,383,660,'补充申请材料');field(288,444,662,'组织名称','星河创客社',{disabled:true});field(288,551,662,'证明材料','星河创客社组织证明.pdf  ·  已上传');btn(288,645,180,'重新选择文件','secondary');text(488,656,450,'保留历次提交材料与审核记录',14,C.muted);text(288,723,662,'本次补充说明',15,C.muted);rect(288,754,662,62,C.white,C.line,8);text(302,769,630,'已补充盖章证明，证明有效期至2027年6月。',16,C.ink);btn(750,839,200,'提交补充材料');
card(998,358,402,546);title(1022,383,354,'申请记录');text(1022,445,354,'11月10日 18:00  ·  已驳回',18,C.orange,true);text(1022,488,354,'证明材料不完整，请补交。',15,C.muted);line(1022,538,354);text(1022,566,354,'11月08日 10:30  ·  已提交',18,C.ink,true);text(1022,609,354,'首次提交身份及组织证明。',15,C.muted);note(1022,689,354,'驳回后7天内沿原申请补交；\n逾期未补交将关闭申请。','orange',88);text(1022,813,354,'关闭后可重新发起认证申请。',14,C.muted);

page('08','活动管理','organizer','活动管理','管理本组织活动的发布、报名与现场工作。');
stat(264,202,266,'进行中的报名','2','本组织活动');stat(554,202,266,'待审核活动','1','可撤回后修改');stat(844,202,266,'草稿','1','继续完善信息');stat(1134,202,266,'本月已结束','3','查看历史记录',C.green);
card(264,348,1136,594);tab(288,374,150,['全部活动','草稿','待审核','已发布']);btn(1210,367,166,'创建活动');table(288,446,1088,[['活动名称 / 场次',370],['状态',160],['报名情况',190],['当前版本',140],['操作',228]],[['冬日设计分享会\n12月05日 14:00–16:00',{text:'已发布 · 已开售',color:C.green},'体验票余12 / 共创票售罄','v3 · 已锁定',{text:'查看详情  /  管理',color:C.blue}],['纸上城市 · 创作沙龙\n12月19日 14:00–16:00',{text:'已发布 · 未开售',color:C.blue},'11月20日 10:00开售','v2 · 已审核',{text:'修改并重新送审',color:C.blue}],['校园声音采集计划\n12月12日 09:30–11:30',{text:'待审核',color:C.orange},'审核提交 11月10日','v1',{text:'查看  /  撤回',color:C.blue}],['春日创作工作坊\n2027年03月20日 14:00',{text:'草稿',color:C.muted},'尚未公开','v1',{text:'继续编辑',color:C.blue}]],92);note(288,871,1088,'已开售活动的配置已锁定；仍可管理名单、检票授权和符合条件的取消处置。','blue',46);

page('09','编辑活动','organizer','活动管理','春日创作工作坊 · 草稿 v1  ·  最近保存 2026-11-12 13:50');
btn(1068,110,140,'保存草稿','secondary');btn(1224,110,176,'提交审核');
card(264,202,1136,208);title(288,224,1088,'基本信息');field(288,277,528,'活动名称','春日创作工作坊');field(840,277,536,'活动地点','创新中心 · 共创教室');
card(264,434,1136,332);title(288,457,1088,'场次与票种');field(288,509,334,'场次开始','2027-03-20 14:00');field(646,509,334,'场次结束','2027-03-20 17:00');field(1004,509,372,'场次容量','60');table(288,613,1088,[['票种名称',270],['票价',180],['分配容量',200],['说明',260],['操作',178]],[['普通票','¥ 0.00','40','免费报名',{text:'编辑',color:C.blue}],['材料票','¥ 25.00','20','含手作材料',{text:'编辑',color:C.blue}]],48);
card(264,790,1136,206);field(288,814,246,'报名开始','2027-03-01 10:00');field(558,814,246,'报名截止','2027-03-19 18:00');field(828,814,246,'实名方式','实名报名  ⌄');field(1098,814,278,'每人每场限购','1');text(288,913,1088,'举办证明：春日工作坊场地许可.pdf  ·  已上传     |     活动简介：用纸张与色彩完成一件小作品。',15,C.muted);text(288,956,1088,'提交须距活动开始至少14天；管理员在提交后7个工作日内完成活动审核。',14,C.blue);

page('10','检票授权','organizer','检票授权','按活动授权检票人员，授权在活动结束后失效。');
card(264,202,1136,168);field(288,225,650,'选择活动','冬日设计分享会  /  12月05日 14:00–16:00');btn(1190,253,186,'添加检票人员');text(288,325,1060,'授权范围覆盖本活动的有效票种；仅取消某个票种不影响其他票种的验票授权。',15,C.muted);
card(264,394,1136,358);title(288,418,1088,'已授权人员');table(288,478,1088,[['检票账号',230],['显示名称',200],['活动范围',300],['授权状态',180],['操作',178]],[['checker_01','陈同学','冬日设计分享会',{text:'有效',color:C.green},{text:'撤销授权',color:C.blue}],['checker_02','周同学','冬日设计分享会',{text:'有效',color:C.green},{text:'撤销授权',color:C.blue}]],72);text(288,696,1050,'验票时间：12月05日 14:00（含）至16:00（不含）。',16,C.muted);
card(264,776,1136,186);title(288,800,1050,'检票人员可以做什么');text(288,854,1050,'允许：在获授权活动内联网核验入场凭证，查看本次核验结果。',17,C.ink);text(288,900,1050,'不提供：报名名单导出、组织日志查询、活动配置修改。',17,C.muted);

page('11','名单与容量统计','organizer','名单与统计','冬日设计分享会 · 下午场 · 数据时间 2026-11-12 14:00');
stat(264,202,266,'体验票总容量','100','12 + 3 + 80 + 5 = 100');stat(554,202,266,'剩余可售','12','未分配容量不参与出售');stat(844,202,266,'已报名占用','80','包含已签到和缺席过期');stat(1134,202,266,'冻结','5','含退款中及退回后冻结',C.orange);
card(264,348,1136,200);title(288,371,1050,'容量分布');const bx=288,by=427,bw=1088;rect(bx,by,bw*.12,24,C.blue,'none',3);rect(bx+bw*.12,by,bw*.03,24,'#7FA3FF');rect(bx+bw*.15,by,bw*.8,24,C.green);rect(bx+bw*.95,by,bw*.05,24,'#EDAD56','none',3);text(288,467,1088,'■ 剩余 12     ■ 预占 3     ■ 已报名占用 80     ■ 冻结 5',16,C.muted);text(288,507,1088,'场次容量 160 = 体验票100 + 共创票40 + 未分配20。未开场：签到0，缺席尚未统计。',14,C.muted);
card(264,572,1136,422);field(288,595,230,'场次','下午场  ⌄');field(538,595,230,'票种','体验票  ⌄');field(788,595,230,'报名状态','全部状态  ⌄');btn(1038,623,104,'查询');btn(1158,623,218,'导出 CSV');table(288,704,1088,[['报名编号',200],['参与者账号',170],['姓名',120],['证件号码',240],['状态',150],['报名时间',208]],[['BM1120101','lin_demo','林同学','**************2416',{text:'已报名',color:C.green},'11-12 13:20'],['BM1120128','chen_demo','陈同学','**************1805',{text:'待支付',color:C.orange},'11-12 14:00'],['BM1120130','zhou_demo','周同学','**************3612',{text:'退款中',color:C.orange},'11-12 13:30']],58);text(288,948,1088,'导出开始时生成名单快照，含场次、票种及核销时间等9个字段；证件仅保留后四位。',14,C.muted);

page('12','取消与退款处置','organizer','取消处置','城市摄影漫步 · 12月12日 09:00–11:00 · 取消范围：整个活动');
card(264,202,1136,220);pill(288,225,112,'已取消',C.red,C.redBg);text(424,228,920,'已停止报名、候补与验票',24,C.ink,true);text(288,282,1088,'取消原因：场地临时封闭，活动无法按原计划举行。',17,C.muted);text(288,325,1088,'取消时间：2026-11-12 13:48  ·  操作账号：xinghe_org',15,C.muted);note(288,363,1088,'所涉入场凭证已失效，取消名额保留记录，不再出售。','red',40);
stat(264,446,266,'需处置明细','24','逐笔显示处理结果');stat(554,446,266,'已完成','20','已取消或已退款',C.green);stat(844,446,266,'退款失败','2','可重试失败项',C.red);stat(1134,446,266,'待核实','2','支付结果继续核实',C.orange);
card(264,592,1136,402);title(288,617,800,'处理明细');btn(1172,611,204,'重试失败项');table(288,679,1088,[['报名编号',200],['原状态',160],['金额',130],['当前进度',200],['说明',240],['操作',158]],[['BM121201','已报名','¥ 39.00',{text:'已退款',color:C.green},'模拟退款已完成','查看'],['BM121202','已报名','¥ 39.00',{text:'退款中',color:C.red},'本次退款失败，待重试',{text:'重试',color:C.blue}],['BM121203','待核实','¥ 39.00',{text:'待核实',color:C.orange},'先确认支付结果',{text:'刷新',color:C.blue}],['BM121204','免费已报名','¥ 0.00',{text:'已取消',color:C.green},'凭证已失效','查看']],58);text(288,961,1088,'2笔退款失败、2笔待核实尚未完成；其他活动不受影响。',14,C.orange);

page('13','审核工作台','admin','审核工作台','审核组织认证和活动版本，记录处理意见。');
stat(264,202,354,'待审组织认证','3','按提交时间排序');stat(642,202,354,'待审活动','5','按活动当前版本审核');stat(1020,202,380,'今日已处理','8','所有处理保留记录',C.green);
card(264,348,1136,178);tab(288,372,168,['活动审核','组织认证']);text(288,424,660,'校园声音采集计划 · 待审 v1',23,C.ink,true);text(288,469,900,'提交：2026-11-10 10:00  ·  场次：2026-12-12 09:30–11:30  ·  星河创客社',15,C.muted);pill(1240,430,136,'审核期限内',C.green,C.greenBg);
card(264,550,710,444);title(288,574,662,'当前版本核对');table(288,633,662,[['检查项目',234],['提交内容',428]],[['组织认证','已通过，组织证明可查'],['时间配置','报名11-20至12-11，场次12-12'],['场次与票种','1个场次 / 2个票种 / 总容量80'],['举办证明','校园场地许可.pdf'],['实名与限购','实名，每人每场1个名额']],51);text(288,950,662,'通过后直接发布当前版本；待审稿须撤回后修改。',14,C.muted);
card(998,550,402,444);title(1022,574,354,'审核意见');text(1022,629,354,'已核对组织证明、时间与容量配置，\n活动内容符合发布要求。',16,C.ink);rect(1022,684,354,129,'#F8FAFD',C.line,7);text(1036,698,326,'填写审核意见…\n驳回时请明确需要修改的内容。',15,C.muted);btn(1022,850,168,'驳回','secondary');btn(1208,850,168,'通过并发布');text(1022,923,354,'组织认证标签页同样支持材料查看、\n通过与填写原因后驳回。',13,C.muted);

page('14','操作日志','organizer','操作日志','仅显示星河创客社的数据，保留成功与失败操作记录。');
card(264,202,1136,158);field(288,224,266,'时间范围','2026-11-12 至 11-12');field(574,224,240,'操作对象','冬日设计分享会');field(834,224,234,'操作账号','全部账号');field(1088,224,158,'结果','全部  ⌄');btn(1264,252,112,'查询');
card(264,384,1136,354);table(288,409,1088,[['服务端时间',190],['账号 / 会话',240],['动作',160],['对象',240],['结果',120],['操作',138]],[['11-12 13:58:21','xinghe_org / S-A21','导出名单','冬日设计分享会',{text:'成功',color:C.green},{text:'详情',color:C.blue}],['11-12 13:52:09','xinghe_org / S-B08','修改配置','冬日设计分享会',{text:'拒绝',color:C.red},{text:'详情',color:C.blue}],['11-12 13:48:02','xinghe_org / S-A21','取消活动','城市摄影漫步',{text:'成功',color:C.green},{text:'详情',color:C.blue}],['11-12 13:35:40','lin_demo / S-U13','报名占额','BM1120101',{text:'成功',color:C.green},{text:'详情',color:C.blue}]],62);
card(264,762,1136,232);title(288,787,1088,'日志详情 · 修改配置被拒绝');text(288,843,530,'操作账号：xinghe_org    角色：组织者\n会话：S-B08    请求编号：RQ-1112-052',16,C.muted);text(850,843,526,'前后状态：已发布 → 已发布\n原因：活动已开售，配置不可修改。',16,C.muted);text(288,949,1088,'日志至少保存180天；此页面提供查询，不提供修改或删除。',14,C.blue);

p={id:'15',name:'手机验票',w:430,h:932,els:[]};pages.push(p);rect(0,0,430,932,C.bg);rect(0,0,430,100,C.nav);text(22,14,200,'14:08',14,C.white,true);text(268,14,140,'● 在线  ▰',14,'#A6E8D5',false,'right');text(22,51,386,'聚场 · 现场验票',23,C.white,true);card(18,118,394,132);text(36,136,358,'冬日设计分享会',22,C.ink,true);text(36,177,358,'2026-12-05 14:00–16:00\n下午场 · 检票账号 checker_01',15,C.muted);pill(286,133,106,'授权有效',C.green,C.greenBg);
rect(18,268,394,250,'#223955','none',14);text(38,287,354,'将入场凭证放入取景框',16,'#D5E2F7',false,'center');rect(127,332,176,145,'#EEF3FA',C.white,12);qr(153,342,124);text(38,484,354,'取景示意',13,'#B6CAE7',false,'center');
card(18,536,394,218);pill(36,554,112,'核销成功',C.green,C.greenBg);text(36,605,350,'林同学 · 体验票',24,C.ink,true);text(36,650,350,'凭证 PZ-20261205-0101\n核销时间 14:08:21 · 本次入场已登记',15,C.muted);btn(36,705,358,'继续扫描', 'primary',36);
rect(18,772,394,78,C.orangeBg,'none',9);text(36,785,358,'重复凭证：提示已使用，不重复签到。\n断网时：核验失败，恢复联网后重试。',14,C.orange);text(18,878,394,'仅可核验获授权活动的有效凭证',14,C.muted,false,'center');text(18,907,394,'原型 · 虚构演示数据',12,C.muted,false,'center');

// 各流程为独立情境。认证申请使用尚未认证的另一组织。
for(const e of pages.find(pg=>pg.id==='07').els)if(e.lines)e.lines=e.lines.map(s=>s.replaceAll('星河创客社','青禾读书社'));
const waitSub=pages.find(pg=>pg.id==='06').els.find(e=>e.lines?.[0]==='主动候补，按加入顺序等待符合条件的名额。');
waitSub.lines=['演示时间 2026-11-12 14:00:42 · 按加入顺序等待符合条件的名额。'];

page('05B','确认退票','participant','我的票夹','冬日设计分享会 · 体验票 · 报名明细 BM202611120101');
card(370,232,920,686);title(406,265,848,'申请全额模拟退款');note(406,323,848,'报名截止前且凭证尚未核销，当前可以申请退票。','green');
text(406,422,848,'退款金额',18,C.muted);text(406,462,848,'¥ 29.00',46,C.blue,true);line(406,542,848);text(406,574,848,'提交后，入场凭证立即停止使用。\n退款处理中仍占用本场次限购额度，退款成功后释放。\n退款完成进度可在“我的票夹”中查看。',18,C.ink);text(406,704,848,'☑  我已确认本次退票信息。',17,C.ink);btn(406,796,398,'返回票夹','secondary');btn(828,796,426,'确认全额模拟退款');

page('05C','退款处理进度','participant','我的票夹','城市摄影漫步 · 报名明细 BM121202 · 2026-11-12 14:00');
card(370,232,920,686);pill(406,264,112,'退款中',C.orange,C.orangeBg);text(406,321,848,'退款尚未完成',30,C.ink,true);text(406,377,848,'本次模拟退款失败，系统将继续重试。当前凭证不可验票。',18,C.muted);text(406,440,848,'应退金额  ¥ 39.00',30,C.blue,true);line(406,506,848);
text(406,540,848,'13:48  ·  活动取消，停止入场',18,C.ink,true);text(406,585,848,'13:49  ·  发起全额模拟退款',18,C.ink,true);text(406,630,848,'13:50  ·  退款失败，等待重试',18,C.orange,true);text(406,701,848,'退款完成后更新为“已退款”。当前仍占用个人限购额度。',16,C.muted);btn(406,796,398,'返回票夹','secondary');btn(828,796,426,'刷新处理进度');

page('13B','组织认证审核','admin','审核工作台','组织认证 · 申请 ORG-20261108-001 · 青禾读书社');
card(264,202,1136,154);pill(288,225,128,'补交后待审',C.orange,C.orangeBg);text(442,228,900,'青禾读书社',25,C.ink,true);text(288,291,1088,'初次提交 11月08日 10:30 · 补交材料 11月12日 14:10 · 保留原申请编号',16,C.muted);
card(264,380,710,550);title(288,407,662,'申请材料与历史');table(288,467,662,[['材料',380],['提交时间',160],['操作',122]],[['青禾读书社组织证明.pdf','11-12 14:10',{text:'查看',color:C.blue}],['负责人身份材料.pdf','11-08 10:30',{text:'查看',color:C.blue}],['原组织证明.pdf','11-08 10:30',{text:'查看',color:C.blue}]],68);line(288,746,662);text(288,773,662,'上次审核：11月10日 18:00 · 驳回',18,C.orange,true);text(288,817,662,'原因：组织证明缺少有效期，请补充有效材料。',16,C.muted);text(288,874,662,'本次补交说明：已补充盖章且有效期内的组织证明。',15,C.muted);
card(998,380,402,550);title(1022,407,354,'审核处理');text(1022,467,354,'核对组织信息与证明材料后，\n填写本次审核意见。',17,C.muted);rect(1022,550,354,160,'#F8FAFD',C.line,8);text(1036,568,326,'审核意见…\n驳回时需要说明补交内容。',16,C.muted);btn(1022,765,168,'驳回','secondary');btn(1208,765,168,'通过认证');text(1022,843,354,'通过后获得提交活动审核的资格。\n驳回后提供7天补交期限。',15,C.muted);

const mobile=pages.find(pg=>pg.id==='15');
const used=structuredClone(mobile);used.id='15B';used.name='重复验票';
for(const e of used.els){if(e.lines)e.lines=e.lines.map(s=>s==='核销成功'?'凭证已使用':s==='林同学 · 体验票'?'本次不予放行':s.startsWith('核销时间')?'首次核销 14:08:21 · 本次未新增签到':s);if(e.y>536&&e.fill===C.greenBg)e.fill=C.orangeBg;if(e.y>536&&e.color===C.green)e.color=C.orange;}
pages.push(used);
const offline=structuredClone(mobile);offline.id='15C';offline.name='断网验票';
for(const e of offline.els){if(e.lines)e.lines=e.lines.map(s=>s==='● 在线  ▰'?'● 离线  ▰':s==='授权有效'?'待联网核验':s==='核销成功'?'核验失败':s==='林同学 · 体验票'?'网络连接已断开':s.startsWith('凭证 PZ-')?'无法查询凭证当前状态':s.startsWith('核销时间')?'恢复联网后请重新核验，当前不可放行':s==='继续扫描'?'重新连接并核验':s);if(e.fill===C.greenBg)e.fill=C.redBg;if(e.color===C.green)e.color=C.red;if(e.lines?.[0]==='● 离线  ▰')e.color='#FFB9BF';}
pages.push(offline);
// 将并列展示的样例放在不同活动中，保持发布时间、限购和认证状态一致。
const replaceOn=(id,from,to)=>{for(const e of pages.find(pg=>pg.id===id).els)if(e.lines)e.lines=e.lines.map(s=>s.replaceAll(from,to));};
// 活动标题保留；只替换关键词输入值。
for(const e of pages.find(pg=>pg.id==='01').els)if(e.lines?.[0]==='设计'){e.lines=['输入关键词'];e.color=C.muted;}
for(const e of pages.find(pg=>pg.id==='14').els)if(e.y===262&&e.lines?.[0]==='冬日设计分享会')e.lines=['全部对象'];
for(const id of ['05','05B'])replaceOn(id,'BM202611120101','BM202611120128');
replaceOn('05','集中查看报名、入场凭证与退款进度。','2026-11-12 14:03 · 模拟支付已完成，入场凭证已签发。');
replaceOn('11','2026-11-12 14:00','2026-11-12 14:10');
replaceOn('11','BM1120101','BM202611120128');
replaceOn('11','11-12 13:20','11-12 14:00');
replaceOn('11','BM1120128','BM202611120129');
// 表内第二笔待支付来自另一账号，创建于14:07。
const statPage=pages.find(pg=>pg.id==='11');
for(const e of statPage.els)if(e.y===823&&e.lines?.[0]==='11-12 14:00')e.lines=['11-12 14:07'];
replaceOn('14','11-12 13:35:40','11-12 14:00:00');
replaceOn('14','BM1120101','BM202611120128');
for(const e of pages.find(pg=>pg.id==='14').els)if(e.type==='text'&&[470,532,594,656].includes(e.y))e.y=e.y===656?470:e.y+62;
replaceOn('01','校园声音采集计划','校园植物观察');
replaceOn('01','纸上城市 · 创作沙龙','活字印刷体验');
replaceOn('05','纸上城市 · 创作沙龙','活字印刷体验');
replaceOn('05','声音采集计划','建筑模型体验课');
replaceOn('06','冬日设计分享会','周末创客开放日');
replaceOn('06','纸上城市 · 标准票','校园夜间观星 · 标准票');
replaceOn('06','校园声音采集','校园植物观察');
for(const pg of pages)for(const e of pg.els)if(e.lines)e.lines=e.lines.map(s=>s.replaceAll('青禾读书社','青岚手作社'));
const filenames={'01':'活动查询','02':'活动详情','03':'报名确认','04':'模拟支付','05':'我的票夹','06':'候补消息','07':'组织认证','08':'活动管理','09':'活动编辑','10':'检票授权','11':'名单统计','12':'取消处置','13':'审核工作台','14':'操作日志','15':'手机验票','05B':'退票确认','05C':'退款进度','13B':'组织认证审核','15B':'重复验票','15C':'断网验票'};
const filename=pg=>`UI${pg.id}_${filenames[pg.id]}.svg`;

const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
function svg(pg){return `<svg xmlns="http://www.w3.org/2000/svg" width="${pg.w}" height="${pg.h}" viewBox="0 0 ${pg.w} ${pg.h}"><title>${esc(pg.name)}</title><desc>聚场活动票务平台UI设计稿，虚构演示数据。</desc>${pg.els.map(e=>e.type==='rect'?`<rect x="${e.x}" y="${e.y}" width="${e.w}" height="${e.h}" rx="${e.r}" fill="${e.fill}" stroke="${e.stroke}"/>`:`<text data-max-width="${e.w}" data-box-x="${e.x}" font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" font-size="${e.size}" fill="${e.color}" font-weight="${e.bold?600:400}" text-anchor="${e.align==='center'?'middle':e.align==='right'?'end':'start'}">${e.lines.map((v,i)=>`<tspan x="${e.align==='center'?e.x+e.w/2:e.align==='right'?e.x+e.w:e.x}" y="${e.y+e.size+i*e.size*1.5}">${esc(v)}</tspan>`).join('')}</text>`).join('')}</svg>`;}
function mx(pg){return `<diagram id="UI${pg.id}" name="UI${pg.id} ${esc(pg.name)}"><mxGraphModel dx="1440" dy="1040" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="${pg.w}" pageHeight="${pg.h}" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>${pg.els.map((e,i)=>{const style=e.type==='rect'?`rounded=${e.r?1:0};absoluteArcSize=1;arcSize=${e.r*2};whiteSpace=wrap;html=0;fillColor=${e.fill};strokeColor=${e.stroke};strokeWidth=1;`:`text;html=0;strokeColor=none;fillColor=none;align=${e.align};verticalAlign=top;whiteSpace=wrap;rounded=0;overflow=visible;fontFamily=Microsoft YaHei;fontSize=${e.size};fontColor=${e.color};fontStyle=${e.bold?1:0};spacing=0;`;return `<mxCell id="u${pg.id}_${i+2}" value="${e.type==='text'?esc(e.lines.join('\n')).replace(/\n/g,'&#xa;'):''}" style="${style}" vertex="1" parent="1"><mxGeometry x="${e.x}" y="${e.y}" width="${e.w}" height="${e.h}" as="geometry"/></mxCell>`;}).join('')}</root></mxGraphModel></diagram>`;}
for(const pg of pages)fs.writeFileSync(path.join(out,filename(pg)),svg(pg),'utf8');
fs.writeFileSync(path.join(out,'UI设计源文件.drawio'),`<?xml version="1.0" encoding="UTF-8"?><mxfile host="app.diagrams.net" type="device" version="29.0.0">${pages.map(mx).join('')}</mxfile>`,'utf8');
fs.writeFileSync(path.join(here,'ui_manifest.json'),JSON.stringify(pages.map(pg=>({id:'UI'+pg.id,name:pg.name,width:pg.w,height:pg.h,file:filename(pg),elements:pg.els.length})),null,2),'utf8');
fs.writeFileSync(path.join(here,'UI预览.html'),`<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>聚场 UI 设计预览</title><style>*{box-sizing:border-box}body{margin:0;font-family:Microsoft YaHei,sans-serif;background:#e9eef6;color:#172b4d}header{background:#142744;color:white;padding:18px 26px;display:flex;gap:24px;align-items:center;position:sticky;top:0}h1{font-size:20px;margin:0}select,button,a{font:inherit}select{padding:9px 14px;border-radius:6px;max-width:300px}small{color:#b9c9e2}main{padding:22px;text-align:center}img{max-width:100%;height:auto;box-shadow:0 4px 32px #172b4d18;background:white}a{color:#b9c9e2;margin-left:auto}button{padding:8px 12px;cursor:pointer}#caption{margin:0 0 16px;color:#62738c;font-size:14px}</style><header><h1>聚场 UI 设计预览</h1><select id="pages">${pages.map(pg=>`<option value="${pg.id}">UI${pg.id} ${pg.name}</option>`).join('')}</select><button id="prev">上一页</button><button id="next">下一页</button><small>15 个主页面 + 5 个状态变体 · 虚构数据</small><a href="../实验2_241220152_严书珩/UI界面/UI设计源文件.drawio">下载可编辑源文件</a></header><main><p id="caption"></p><img id="screen" alt="UI设计稿"></main><script>const items=${JSON.stringify(pages.map(pg=>({id:pg.id,name:pg.name,w:pg.w,h:pg.h,file:filename(pg)})))};const select=document.querySelector('#pages'),img=document.querySelector('#screen');function show(){const item=items.find(i=>i.id===select.value);img.src='../实验2_241220152_严书珩/UI界面/'+item.file;img.style.width=item.w+'px';document.querySelector('#caption').textContent='UI'+item.id+' · '+item.name+' · '+item.w+' × '+item.h;document.title=item.name+' | 聚场 UI 设计预览';}select.onchange=show;document.querySelector('#prev').onclick=()=>{select.selectedIndex=Math.max(0,select.selectedIndex-1);show()};document.querySelector('#next').onclick=()=>{select.selectedIndex=Math.min(items.length-1,select.selectedIndex+1);show()};show();</script></html>`,'utf8');
console.log(JSON.stringify({pages:pages.length,svg:out,drawio:path.join(out,'UI设计源文件.drawio'),elements:pages.reduce((a,b)=>a+b.els.length,0)}));
