// Exercise the dashboard handlers without installing a browser driver.
const vm=require('node:vm'), assert=require('node:assert/strict')
const html=require('node:fs').readFileSync(__dirname+'/index.html','utf8')
const elements=Object.fromEntries([...html.matchAll(/id="(\w+)"/g)].map(m=>[m[1],{setAttribute(k,v){this[k]=v}}]))
const ctx={Book:require('./book'),document:{getElementById:id=>elements[id]}}
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],ctx)
const e=elements
assert(!e.chart.points.includes('NaN'))
e.qty.value='3'
e.limit.value='1'
e.ticket.onsubmit({preventDefault(){},submitter:{value:'B'}})
assert.match(e.openOrders.innerHTML,/Buy 3/)
ctx.cancelOrder(Number(e.openOrders.innerHTML.match(/cancelOrder\((\d+)/)[1]))
assert.equal(e.openOrders.innerHTML,'No open orders')
e.kind.value='Market'
e.kind.onchange()
e.ticket.onsubmit({preventDefault(){},submitter:{value:'S'}})
assert.match(e.status.textContent,/3 filled/)
for(let i=0;i<100;i++) e.step.onclick()
assert(!e.chart.points.includes('NaN'))
console.log('Dashboard logic passed')
