import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,TreeProvider,TreeItemProvider,TreeItemLayout} from '@fluentui/react-components'

function Item({value,branch,open}){
  const refs=React.useMemo(()=>Object.fromEntries(
    ['treeItem','selection','expandIcon','layout','actions','subtree'].map(k=>[k+'Ref',React.createRef()])),[])
  return <TreeItemProvider value={{...refs,value,itemType:branch?'branch':'leaf',open}}>
    <TreeItemLayout>{value}</TreeItemLayout>
  </TreeItemProvider>
}
function Page(){
  const [n,next]=React.useReducer(x=>(x+1)%4,0)
  const size=n>=2?'small':'medium'
  const open=n%2===1
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div id="host" style={{padding:20,width:280,display:'flex',flexDirection:'column',gap:12}}>
      <Button onClick={next}>Change tree</Button>
      <TreeProvider value={{appearance:'subtle',selectionMode:'none',size}}>
        <Item value="Projects" branch open={open}/>
        <TreeProvider value={{appearance:'subtle',selectionMode:'none',size:'medium'}}>
          <Item value="Reports"/>
        </TreeProvider>
        <Item value="Files"/>
      </TreeProvider>
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
