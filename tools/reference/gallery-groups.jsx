import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,TabList,Tab,Accordion,AccordionItem,AccordionHeader,
  AccordionPanel,Body1,Tree,TreeItem,TreeItemLayout,TreeItemPersonaLayout,Avatar,TreeRootReset,
  FlatTree,FlatTreeItem} from '@fluentui/react-components'

function icon(d){
  return <svg width="1em" height="1em" viewBox="0 0 20 20"><path fill="currentColor" d={d}/></svg>
}
function Sheet(){
  const [opened,setOpened]=React.useState([])
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <main style={{width:546,padding:16,display:'flex',gap:24,flexDirection:'column'}}>
      <TabList id="views" aria-label="Project views" appearance="filled-circular" defaultSelectedValue="Overview">
        <Tab value="Overview" icon={icon('M3 3H9V9H3ZM11 3H17V9H11ZM3 11H9V17H3ZM11 11H17V17H11Z')}>Overview</Tab>
        <Tab value="Private" disabled>Private</Tab>
        <Tab value="Timeline" icon={icon('M3 3H10V6H3ZM6 8H14V11H6ZM10 13H17V16H10Z')}>Timeline</Tab>
      </TabList>
      <TabList id="period" aria-label="Reporting period" appearance="subtle" vertical selectTabOnFocus defaultSelectedValue="Week">
        <Tab value="Week">Week</Tab><Tab value="Month">Month</Tab>
      </TabList>
      <Accordion id="checklist" multiple collapsible defaultOpenItems={['scope']}>
        <AccordionItem value="scope"><AccordionHeader>Scope</AccordionHeader>
          <AccordionPanel><Body1>Confirm the milestone with the project owner.</Body1></AccordionPanel></AccordionItem>
        <AccordionItem value="review" disabled><AccordionHeader>Review pending</AccordionHeader>
          <AccordionPanel><Body1>Waiting for approval.</Body1></AccordionPanel></AccordionItem>
        <AccordionItem value="release"><AccordionHeader expandIconPosition="end">Release notes</AccordionHeader>
          <AccordionPanel><Body1>Include the version number and a summary of changes.</Body1></AccordionPanel></AccordionItem>
      </Accordion>
      <Tree id="files" aria-label="Workspace files">
        <TreeItem itemType="branch" value="team"><TreeItemLayout>Team folder</TreeItemLayout>
          <Tree>
            <TreeItem itemType="leaf" value="owner"><TreeItemPersonaLayout media={{'aria-hidden':true,children:<Avatar name="Maya Chen"/>}}
              description="Folder owner">Maya Chen</TreeItemPersonaLayout></TreeItem>
            <TreeItem itemType="leaf" value="notes"><TreeItemLayout>Meeting notes</TreeItemLayout></TreeItem>
          </Tree>
        </TreeItem>
        <TreeItem itemType="leaf" value="archive"><TreeItemLayout>Shared archive</TreeItemLayout></TreeItem>
      </Tree>
      <section style={{display:'grid',gridTemplateColumns:'261px 261px',gap:24,alignItems:'start'}}>
        <Tree id="bookmarks" size="small" aria-label="Bookmarks">
          <TreeItem itemType="leaf" value="shared"><TreeItemLayout>Saved on this device</TreeItemLayout>
            <TreeRootReset>
              <Tree id="local" aria-label="Local bookmarks">
                <TreeItem itemType="branch" value="shared"><TreeItemLayout>Offline folder</TreeItemLayout>
                  <Tree><TreeItem itemType="leaf" value="plan"><TreeItemLayout>Travel plan</TreeItemLayout></TreeItem></Tree>
                </TreeItem>
                <TreeItem itemType="leaf" value="tickets"><TreeItemLayout>Tickets</TreeItemLayout></TreeItem>
              </Tree>
            </TreeRootReset>
          </TreeItem>
        </Tree>
        <FlatTree id="flat" size="small" aria-label="Project index" openItems={opened} onOpenChange={(_,d)=>setOpened([...d.openItems])}>
          {[['team','Design files',1,1],['palette','Color palette',2,1],['fonts','Font samples',2,2],['release','Release notes',1,2]]
            .filter(([, ,level])=>level===1||opened.includes('team'))
            .map(([id,title,level,pos])=><FlatTreeItem key={id} value={id} itemType={id==='team'?'branch':'leaf'}
              parentValue={level===2?'team':undefined} aria-level={level} aria-posinset={pos} aria-setsize={2}>
              <TreeItemLayout>{title}</TreeItemLayout>
            </FlatTreeItem>)}
        </FlatTree>
      </section>
    </main>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sheet/>)
