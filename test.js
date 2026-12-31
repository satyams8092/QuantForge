const Book = require('./book')
const assert = require('node:assert/strict')
const b = new Book()
const input=[], output=[]
function send(op,n,p) {
  input.push([op,n,p].join(' ').trim())
  if(op==='C'){
    const ok=b.cancel(n)
    output.push('C '+n+' '+Number(ok))
    return ok
  }
  const r=b.submit(op==='B',n,p)
  for(const f of r.fills) output.push(['F',f.id,f.maker,f.q,f.p].join(' '))
  output.push(['A',r.id,r.rest,r.expired].join(' '))
  return r
}
send('S',5,102)
send('S',3,101)
send('S',4,101)
assert.deepEqual(send('B',6,102).fills.map(f=>[f.maker,f.q,f.p]),[[2,3,101],[3,3,101]])
assert.equal(send('B',2,101).rest,1)
assert.equal(send('C',5),true)
assert.equal(send('C',5),false)
assert.equal(send('B',7,0).expired,2)
assert.equal(send('S',2,0).expired,2)
send('B',3,105)
assert.equal(send('S',2,99).fills[0].p,105)
assert.throws(()=>b.submit(true,-1,0))
let seed=9
const rand=n=>Math.floor(((seed=seed*16807%2147483647)/2147483647)*n)
for(let i=0;i<10000;i++){
  if(rand(5)===0 && b.orders.length) {
    assert(send('C',b.orders[rand(b.orders.length)].id))
    continue
  }
  const before=b.orders.reduce((s,o)=>s+o.q,0)
  const size=1+rand(100)
  const r=send(rand(2)?'B':'S',size,rand(6)?90+rand(21):0)
  const filled=r.fills.reduce((s,f)=>s+f.q,0)
  assert.equal(size,filled+r.expired+r.rest)
  assert.equal(before-filled+r.rest,b.orders.reduce((s,o)=>s+o.q,0))
  assert((b.side(true)[0]?.p??0)<(b.side(false)[0]?.p??Infinity))
}
console.log('JS checks passed',input.length,'events')
if(process.argv[2]){
  const data=require('node:child_process').execFileSync(process.argv[2],[],{
    input:input.join('\n')+'\n',encoding:'utf8',maxBuffer:8000000
  }).trim().split(/\r?\n/)
  assert.equal(data.length,output.length)
  output.forEach((line,i)=>assert.equal(data[i],line,'output line '+(i+1)))
  console.log('Native parity passed')
}
