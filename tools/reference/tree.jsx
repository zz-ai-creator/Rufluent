import React from 'react'
import {createRoot} from 'react-dom/client'
import {FlatTree,FlatTreeItem,Tree,TreeItem,TreeItemLayout,TreeItemPersonaLayout,Avatar,Button,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function Layout({children}){
  if(!window.persona)return <TreeItemLayout>{children}</TreeItemLayout>
  const [name,role]={
    Projects:['Ada Lovelace','Director'],Finance:['Grace Hopper','Finance'],
    Design:['Alan Turing','Design'],Icons:['Katherine Johnson','Icons'],
    Tokens:['Margaret Hamilton','Tokens'],Archive:['Edsger Dijkstra']
  }[children]
  return <TreeItemPersonaLayout media={{'aria-hidden':true,children:<Avatar name={name}/>}} description={role}>{name}</TreeItemPersonaLayout>
}

function Sample(){
  const [opened,expand]=React.useState([])
  const [history,record]=React.useState('')
  const [checked,setChecked]=React.useState(['F'])
  const single=window.mode==='--single'
  const selector=window.selection?{selectionMode:single?'single':'multiselect',checkedItems:checked,
    defaultOpenItems:['P','D'],onCheckedChange:(_,d)=>{
      record(h=>h+d.value+(d.checked?'1':'0'))
      if(window.mode!=='--locked')setChecked(Array.from(d.checkedItems))
    }}:{}
  const control=window.mode==='--controlled'?{openItems:[]}:{}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{height:'100vh',display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:20,boxSizing:'border-box'}}>
    <Button>Before</Button>
    {window.mode.startsWith('--flat') ?
      <FlatTree aria-label="Workspace" size={window.mode.endsWith('small')?'small':'medium'}
          style={{width:292}} openItems={opened} onOpenChange={(_,d)=>{
            expand(Array.from(d.openItems))
            record(h=>h+d.value+(d.open?'+':'-'))
          }}>
        {[
          ['P','Projects',1,1,null,true],['F','Finance',2,1,'P'],['D','Design',2,2,'P',true],
          ['I','Icons',3,1,'D'],['T','Tokens',3,2,'D'],['A','Archive',1,2]
        ].filter(([, ,level])=>level===1||opened.includes('P')&&(level===2||opened.includes('D')))
          .map(([value,title,level,pos,parent,branch])=>
            <FlatTreeItem key={value} value={value} itemType={branch?'branch':'leaf'}
                parentValue={parent??undefined} aria-level={level} aria-posinset={pos} aria-setsize={2}>
              <Layout>{title}</Layout>
            </FlatTreeItem>)}
      </FlatTree> :
    <Tree aria-label="Workspace" size={window.mode.endsWith('small')?'small':'medium'} style={{width:292}}
        {...selector} {...control} onOpenChange={(_,d)=>record(h=>h+d.value+(d.open?'+':'-'))}>
      <TreeItem itemType="branch" value="P">
        <Layout>Projects</Layout>
        <Tree>
          <TreeItem itemType="leaf" value="F"><Layout>Finance</Layout></TreeItem>
          <TreeItem itemType="branch" value="D">
            <Layout>Design</Layout>
            <Tree>
              <TreeItem itemType="leaf" value="I"><Layout>Icons</Layout></TreeItem>
              <TreeItem itemType="leaf" value="T"><Layout>Tokens</Layout></TreeItem>
            </Tree>
          </TreeItem>
        </Tree>
      </TreeItem>
      <TreeItem itemType="leaf" value="A"><Layout>Archive</Layout></TreeItem>
    </Tree>}
    <Button>After</Button>
    <span id="history">Requests {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sample/>)
