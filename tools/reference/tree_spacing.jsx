import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Tree,TreeItem,TreeItemLayout,TreeItemPersonaLayout,
  FlatTree,FlatTreeItem} from '@fluentui/react-components'

const custom={spacingVerticalXXS:'7px',spacingVerticalXS:'13px',spacingVerticalMNudge:'15px',
  spacingHorizontalNone:'3px',spacingHorizontalXXS:'6px',spacingHorizontalXS:'9px',spacingHorizontalS:'14px'}
const sample={display:'flex',flexDirection:'column',width:332}
const expanded=['A','B']
function Person({name,description}){
  return <TreeItemPersonaLayout media={<span style={{display:'block',width:18,height:18,background:'#5880ad'}}/>}
    description={description}>{name}</TreeItemPersonaLayout>
}
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%6,0)
  const base=window.dark?webDarkTheme:webLightTheme
  const theme=[1,2].includes(step)?{...base,...custom}:step>=4?{...base,spacingHorizontalXXL:'32px'}:base
  return <FluentProvider theme={theme} dir={[2,3,5].includes(step)?'rtl':'ltr'}
      style={{display:'flex',flexDirection:'column',gap:16,height:'100vh',padding:16,boxSizing:'border-box'}}>
    <button style={{width:96,height:32,alignSelf:'center'}} onClick={next}>Next</button>
    <div style={{display:'flex',gap:24}}>
      <div style={sample}>
        <Tree aria-label="People" defaultOpenItems={expanded}>
          <TreeItem itemType="branch" value="A">
            <TreeItemLayout>People</TreeItemLayout>
            <Tree>
              <TreeItem itemType="branch" value="B">
                <Person name="Ada" description="Director"/>
                <Tree>
                  <TreeItem itemType="leaf" value="C"><Person name="Ben"/></TreeItem>
                  <TreeItem itemType="leaf" value="D"><TreeItemLayout>Projects</TreeItemLayout></TreeItem>
                </Tree>
              </TreeItem>
              <TreeItem itemType="leaf" value="E"><TreeItemLayout>Files</TreeItemLayout></TreeItem>
            </Tree>
          </TreeItem>
          <TreeItem itemType="leaf" value="F"><TreeItemLayout>Archive</TreeItemLayout></TreeItem>
        </Tree>
      </div>
      <div style={sample}>
        <FlatTree aria-label="Library" size="small" openItems={expanded}>
          {[
            ['A','Library',1,1,2,null,true], ['B','Art',2,1,1,'A',true],
            ['C','Design',3,1,2,'B'], ['D','Cleo',3,2,2,'B'], ['E','Catalog',1,2,2]
          ].map(([value,name,level,pos,total,parent,branch])=>
            <FlatTreeItem key={value} value={value} itemType={branch?'branch':'leaf'}
              parentValue={parent??undefined} aria-level={level} aria-posinset={pos} aria-setsize={total}>
              {name==='Cleo'?<Person name={name} description="Designer"/>:<TreeItemLayout>{name}</TreeItemLayout>}
            </FlatTreeItem>)}
        </FlatTree>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
