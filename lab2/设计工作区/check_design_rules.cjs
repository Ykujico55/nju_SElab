const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const uml=path.join(root,'实验2_241220152_严书珩','UML');
const ui=path.join(root,'实验2_241220152_严书珩','UI界面');
const read=(folder,file)=>fs.readFileSync(path.join(folder,file),'utf8');
const one=read(uml,'01_UML类图_活动与权限.puml');
const two=read(uml,'02_UML类图_报名与名额.puml');
const lifecycle=read(uml,'04_UML状态图_报名生命周期.puml');
const payment=read(uml,'06_UML时序图_报名与支付.puml');
const activity=read(uml,'09_UML状态图_活动版本.puml');
const checks=[];
function check(name,fn){fn();checks.push({name,result:'passed'});}
check('账号四身份互斥且固定',()=>{
  for(const role of ['ParticipantAccount','OrganizerAccount','InspectorAccount','AdminAccount']){
    assert.match(one,new RegExp(`Account <\\|-- ${role}`));
  }
  assert.match(one,/role: Role \{readOnly\}/);
  assert.match(one,/complete, disjoint/);
  assert.match(one,/InspectorAccount "1" -- "0\.\.\*" CheckinGrant/);
});
check('参与者引用与支付通知记录一致',()=>{
  assert.match(two,/class "普通参与者账号" as ParticipantAccount/);
  assert.match(two,/PaymentRecord "1" \*-- "0\.\.\*" PaymentNotification/);
  assert.match(two,/receivedAt: Instant/);assert.match(two,/handlingResult/);
});
check('逾期支付失败且不从已取消恢复为退款中',()=>{
  assert.doesNotMatch(lifecycle,/Cancelled\s*-->\s*Refunding/);
  assert.match(payment,/当前时间已到截止 \/ 报名已取消/);
  assert.match(payment,/支付失败：资格已过期；未扣款、无迟付退款/);
  assert.match(payment,/通知接收可以晚于截止，但付款成功时刻必须早于支付截止/);
  const failed=read(ui,'UI04B_付款超时失败.svg');
  assert.match(failed,/没有产生付款、入场凭证或退款记录/);
});
check('最早开售整版锁定及版本审核链完整',()=>{
  assert.match(activity,/所有场次中最早的报名开始时刻/);
  assert.match(activity,/含尚未开售的晚场/);
  for(const [from,to] of [['Draft','Pending'],['Pending','Rejected'],['Rejected','Draft'],['Pending','Published'],['Published','Locked']])assert.match(activity,new RegExp(`${from} -[a-z]*-> ${to}`));
});
check('双场次编辑与驳回重提发布反馈均已绘制',()=>{
  const manifest=JSON.parse(read(__dirname,'ui_manifest.json'));
  for(const id of ['UI04B','UI09B','UI09C','UI08B','UI08C'])assert.ok(manifest.some(p=>p.id===id),id);
  const edit=read(ui,'UI09_活动编辑.svg');
  for(const label of ['上午场','下午场','新增场次','新增票种','活动简介','选择证明'])assert.ok(edit.includes(label),label);
  assert.match(read(ui,'UI09B_票种编辑校验.svg'),/当前合计65/);
  assert.match(read(ui,'UI09C_修订活动版本.svg'),/修订草稿 v2/);
  assert.match(read(ui,'UI08C_发布成功反馈.svg'),/2027-03-01 10:00/);
});
const result={scope:'设计图源、UI文案和流程映射静态核对',checks};
fs.writeFileSync(path.join(__dirname,'检查','规则一致性检查.json'),JSON.stringify(result,null,2));
console.log(JSON.stringify(result));
