const fs = require('node:fs')
const path = require('node:path')
const {execFileSync} = require('node:child_process')

function replay(source) {
  const rows = source.split(/\r?\n/).map(s => s.split('#')[0].trim()).filter(Boolean)
  const commands = rows.map((line,i) => {
    const fields = line.split(/\s+/)
    const [op, n, p] = fields
    if (!['B','S','C'].includes(op) || fields.length !== (op==='C'?2:3) ||
        fields.slice(1).some(v=>!/^\d+$/.test(v) || !Number.isSafeInteger(+v)) || +n===0)
      throw Error('Invalid command '+(i+1)+' — '+line)
    return fields.join(' ')
  })
  const data = execFileSync(path.join(__dirname,'exchange.exe'),[],{
    encoding:'utf8', input:commands.join('\n')+(commands.length?'\n':''),
    maxBuffer:64*1024*1024
  })
  const open = new Map(), fills = []
  let quantity=0n, turnover=0n, expired=0n, rejectedCancels=0
  for (const line of data.trim().split(/\r?\n/).filter(Boolean)) {
    const [type,id,a,b,c]=line.split(' ')
    if(type==='F') {
      const q=BigInt(b), remaining=open.get(a)-q
      if(remaining) open.set(a,remaining)
      else open.delete(a)
      quantity+=q
      turnover+=q*BigInt(c)
      fills.push({taker:id,maker:a,quantity:b,pricePaise:c})
    } else if(type==='A') {
      if(BigInt(a)) open.set(id,BigInt(a))
      expired+=BigInt(b)
    } else if(type==='C') {
      if(a==='1') open.delete(id)
      else rejectedCancels++
    } else throw Error('Unexpected response '+line)
  }
  return {commands:commands.length,fills,quantity:String(quantity),turnoverPaise:String(turnover),
    expired:String(expired),rejectedCancels,resting:Object.fromEntries([...open].map(([id,q])=>[id,String(q)]))}
}
module.exports=replay
if(require.main===module) {
  const report=replay(fs.readFileSync(process.argv[2] || path.join(__dirname,'sample.orders'),'utf8'))
  console.log(JSON.stringify(report,null,2))
}
