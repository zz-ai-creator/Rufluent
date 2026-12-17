// Build once per model revision. Values must be unique, including "".
function radioIndex(rows,slint){
 const order=[],ranks=[],positions=new Map();
 for(const [i,row] of rows.entries()){
  if(positions.has(row.value))throw new Error('Duplicate radio value: '+row.value);
  positions.set(row.value,i);
  ranks.push(order.length);
  if(!row.disabled)order.push(i);
 }
 const models={order:new slint.ArrayModel(order),ranks:new slint.ArrayModel(ranks)};
 return (value,focus)=>({...models,selected:positions.get(value)??-1,restored:positions.get(focus)??-1});
}
module.exports={radioIndex};
