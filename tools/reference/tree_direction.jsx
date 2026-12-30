import React from 'react'
import {createRoot} from 'react-dom/client'
import {Avatar,Button,FluentProvider,Tree,TreeItem,TreeItemLayout,TreeItemPersonaLayout,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function Person({name,job}){
  return <TreeItemPersonaLayout media={{'aria-hidden':true,children:<Avatar name={name}/>}}
    description={job}>{name}</TreeItemPersonaLayout>
}

function People({size,dir}){
  return <div dir={dir} style={{width:312}}>
    <Tree aria-label="People" size={size} defaultOpenItems={['A','B']}>
      <TreeItem itemType="branch" value="A">
        <Person name="Ada Lovelace" job="Director"/>
        <Tree>
          <TreeItem itemType="branch" value="B">
            <Person name="Alan Turing" job="Research (UK)"/>
            <Tree>
              <TreeItem itemType="leaf" value="C"><Person name="Katherine Coleman Goble Johnson" job="Flight team"/></TreeItem>
              <TreeItem itemType="leaf" value="D"><Person name="Grace Hopper"/></TreeItem>
            </Tree>
          </TreeItem>
          <TreeItem itemType="branch" value="E">
            <Person name="Mary Jackson" job="Engineering"/>
            <Tree><TreeItem itemType="leaf" value="F"><TreeItemLayout>Flight</TreeItemLayout></TreeItem></Tree>
          </TreeItem>
        </Tree>
      </TreeItem>
      <TreeItem itemType="branch" value="G">
        <TreeItemLayout>Archive</TreeItemLayout>
        <Tree><TreeItem itemType="leaf" value="H"><TreeItemLayout>Records</TreeItemLayout></TreeItem></Tree>
      </TreeItem>
    </Tree>
  </div>
}

function Page(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{height:'100vh',padding:20,boxSizing:'border-box',display:'flex',flexDirection:'column',gap:16}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <People/><People size="small" dir="ltr"/><People dir="rtl"/>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
