class Book {
  constructor() {
    this.orders = []
    this.id = 0
    this.tape = []
  }
  cancel(id) {
    const i = this.orders.findIndex(o => o.id === id)
    if (i < 0) return false
    this.orders.splice(i,1)
    return true
  }
  side(buy) {
    return this.orders.filter(o => o.buy === buy)
      .sort((a,b) => (buy ? b.p-a.p : a.p-b.p) || a.id-b.id)
  }
  submit(buy,q,p,mine=false) {
    if (typeof buy !== 'boolean' || !Number.isSafeInteger(q) || q<=0 ||
        !Number.isSafeInteger(p) || p<0) throw Error('Invalid order')
    const id = ++this.id, fills = []
    for (const m of this.side(!buy)) {
      if (!q || (p && (buy ? m.p>p : m.p<p))) break
      const size = Math.min(q,m.q)
      const fill = {id,maker:m.id,q:size,p:m.p,buy}
      fills.push(fill)
      this.tape.unshift(fill)
      this.tape.length = Math.min(120,this.tape.length)
      q -= size
      m.q -= size
      if (!m.q) this.cancel(m.id)
    }
    if (q && p) this.orders.push({buy,q,p,id,mine})
    return {id,fills,rest:p?q:0,expired:p?0:q}
  }
}
if (typeof module !== 'undefined') module.exports = Book
