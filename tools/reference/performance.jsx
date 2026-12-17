import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,Input,FluentProvider,webLightTheme} from '@fluentui/react-components'

function App(){
  const [query,setQuery]=React.useState('')
  const [rows,setRows]=React.useState(()=>Array.from({length:100},(_,i)=>({id:String(i+1),title:'Row '+String(i+1).padStart(3,'0')})))
  function update(id){
    if(id==='100'){
      const until=Date.now()+100
      while(Date.now()<until){}
    }
    const from=rows[0].title.startsWith('Row')?'Row':'Item'
    const to=from==='Row'?'Item':'Row'
    setRows(rows.map(row=>({id:row.id,title:row.title.replace(from,to)})))
  }
  return <FluentProvider theme={webLightTheme} style={{display:'flex',flexDirection:'column',height:600}}>
    <Input aria-label="Search" value={query} onChange={(_,data)=>setQuery(data.value)}/>
    <div id="list" style={{overflowY:'auto',minHeight:0,flex:1}}>
      {rows.map(row=><div key={row.id} style={{height:32,display:'flex',flexDirection:'column'}}>
        <Button onClick={()=>update(row.id)}>{row.title}</Button>
      </div>)}
    </div>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<App/>)
