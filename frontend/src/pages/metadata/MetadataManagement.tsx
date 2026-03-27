import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Tabs,
  Tab,
  Grid,
  Paper,
  TreeView,
  TreeItem,
  Alert,
} from '@mui/material';
import {
  Search as SearchIcon,
  AccountTree as LineageIcon,
  Description as DictIcon,
  Add as AddIcon,
  ChevronRight as ChevronRightIcon,
  ExpandMore as ExpandMoreIcon,
} from '@mui/icons-material';

interface DataDictionary {
  name: string;
  description: string;
  data_type: string;
  business_name: string;
  business_definition: string;
  source_table: string;
  source_column: string;
  owner: string;
  tags: string[];
  classification: string;
}

interface LineageNode {
  id: string;
  name: string;
  type: 'table' | 'column' | 'metric';
}

interface LineageEdge {
  source: string;
  target: string;
  transformation: string;
}

export const MetadataManagement: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [dictionaries, setDictionaries] = useState<DataDictionary[]>([]);
  const [searchKeyword, setSearchKeyword] = useState('');
  const [searchResults, setSearchResults] = useState<DataDictionary[]>([]);
  const [lineageGraph, setLineageGraph] = useState<{
    nodes: LineageNode[];
    edges: LineageEdge[];
  } | null>(null);
  const [selectedNode, setSelectedNode] = useState<string>('');
  const [detailDialogOpen, setDetailDialogOpen] = useState(false);
  const [selectedDict, setSelectedDict] = useState<DataDictionary | null>(null);

  useEffect(() => {
    fetchDictionaries();
    fetchLineageGraph();
  }, []);

  const fetchDictionaries = async () => {
    try {
      const response = await fetch('/api/metadata/dictionaries');
      const data = await response.json();
      setDictionaries(data);
    } catch (error) {
      console.error('Failed to fetch dictionaries:', error);
    }
  };

  const fetchLineageGraph = async () => {
    try {
      const response = await fetch('/api/metadata/lineage');
      const data = await response.json();
      setLineageGraph(data);
    } catch (error) {
      console.error('Failed to fetch lineage:', error);
    }
  };

  const handleSearch = async () => {
    if (!searchKeyword.trim()) {
      setSearchResults([]);
      return;
    }

    try {
      const response = await fetch(`/api/metadata/search?keyword=${encodeURIComponent(searchKeyword)}`);
      const data = await response.json();
      setSearchResults(data);
    } catch (error) {
      console.error('Failed to search:', error);
    }
  };

  const getUpstreamNodes = (nodeId: string): LineageNode[] => {
    if (!lineageGraph) return [];
    
    const upstream: LineageNode[] = [];
    const visited = new Set<string>();
    
    const traverse = (id: string) => {
      if (visited.has(id)) return;
      visited.add(id);
      
      lineageGraph.edges
        .filter(e => e.target === id)
        .forEach(e => {
          const node = lineageGraph.nodes.find(n => n.id === e.source);
          if (node) {
            upstream.push(node);
            traverse(e.source);
          }
        });
    };
    
    traverse(nodeId);
    return upstream;
  };

  const getDownstreamNodes = (nodeId: string): LineageNode[] => {
    if (!lineageGraph) return [];
    
    const downstream: LineageNode[] = [];
    const visited = new Set<string>();
    
    const traverse = (id: string) => {
      if (visited.has(id)) return;
      visited.add(id);
      
      lineageGraph.edges
        .filter(e => e.source === id)
        .forEach(e => {
          const node = lineageGraph.nodes.find(n => n.id === e.target);
          if (node) {
            downstream.push(node);
            traverse(e.target);
          }
        });
    };
    
    traverse(nodeId);
    return downstream;
  };

  const getClassificationColor = (classification: string) => {
    switch (classification) {
      case '公开': return 'success';
      case '内部': return 'info';
      case '机密': return 'error';
      default: return 'default';
    }
  };

  return (
    <Box>
      <Typography variant="h5" sx={{ mb: 2 }}>元数据管理</Typography>

      <Card>
        <Tabs value={tabValue} onChange={(e, v) => setTabValue(v)}>
          <Tab label="数据字典" />
          <Tab label="数据血缘" />
          <Tab label="搜索" />
        </Tabs>

        {/* 数据字典 */}
        <TabPanel value={tabValue} index={0}>
          <Box sx={{ mb: 2 }}>
            <Button variant="contained" startIcon={<AddIcon />}>
              新建数据字典
            </Button>
          </Box>
          
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>字段名</TableCell>
                <TableCell>业务名称</TableCell>
                <TableCell>数据类型</TableCell>
                <TableCell>来源表</TableCell>
                <TableCell>责任人</TableCell>
                <TableCell>分类</TableCell>
                <TableCell>操作</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {dictionaries.map((dict, index) => (
                <TableRow key={index}>
                  <TableCell>{dict.name}</TableCell>
                  <TableCell>{dict.business_name}</TableCell>
                  <TableCell>{dict.data_type}</TableCell>
                  <TableCell>{dict.source_table}</TableCell>
                  <TableCell>{dict.owner}</TableCell>
                  <TableCell>
                    <Chip
                      label={dict.classification}
                      color={getClassificationColor(dict.classification)}
                      size="small"
                    />
                  </TableCell>
                  <TableCell>
                    <Button
                      size="small"
                      onClick={() => {
                        setSelectedDict(dict);
                        setDetailDialogOpen(true);
                      }}
                    >
                      详情
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TabPanel>

        {/* 数据血缘 */}
        <TabPanel value={tabValue} index={1}>
          <Grid container spacing={2}>
            <Grid item xs={4}>
              <Paper sx={{ p: 2, height: '100%' }}>
                <Typography variant="subtitle1" sx={{ mb: 2 }}>
                  <LineageIcon sx={{ mr: 1, verticalAlign: 'middle' }} />
                  数据资产
                </Typography>
                {lineageGraph && (
                  <TreeView
                    defaultCollapseIcon={<ExpandMoreIcon />}
                    defaultExpandIcon={<ChevronRightIcon />}
                  >
                    {Array.from(new Set(lineageGraph.nodes.map(n => n.type))).map(type => (
                      <TreeItem key={type} nodeId={type} label={type.toUpperCase()}>
                        {lineageGraph.nodes
                          .filter(n => n.type === type)
                          .map(node => (
                            <TreeItem
                              key={node.id}
                              nodeId={node.id}
                              label={node.name}
                              onClick={() => setSelectedNode(node.id)}
                            />
                          ))}
                      </TreeItem>
                    ))}
                  </TreeView>
                )}
              </Paper>
            </Grid>
            <Grid item xs={8}>
              <Paper sx={{ p: 2 }}>
                {selectedNode ? (
                  <>
                    <Typography variant="subtitle1" sx={{ mb: 2 }}>
                      血缘分析: {lineageGraph?.nodes.find(n => n.id === selectedNode)?.name}
                    </Typography>
                    <Grid container spacing={2}>
                      <Grid item xs={6}>
                        <Typography variant="subtitle2">上游数据源</Typography>
                        <Table size="small">
                          <TableHead>
                            <TableRow>
                              <TableCell>名称</TableCell>
                              <TableCell>类型</TableCell>
                            </TableRow>
                          </TableHead>
                          <TableBody>
                            {getUpstreamNodes(selectedNode).map(node => (
                              <TableRow key={node.id}>
                                <TableCell>{node.name}</TableCell>
                                <TableCell>
                                  <Chip label={node.type} size="small" />
                                </TableCell>
                              </TableRow>
                            ))}
                          </TableBody>
                        </Table>
                      </Grid>
                      <Grid item xs={6}>
                        <Typography variant="subtitle2">下游数据应用</Typography>
                        <Table size="small">
                          <TableHead>
                            <TableRow>
                              <TableCell>名称</TableCell>
                              <TableCell>类型</TableCell>
                            </TableRow>
                          </TableHead>
                          <TableBody>
                            {getDownstreamNodes(selectedNode).map(node => (
                              <TableRow key={node.id}>
                                <TableCell>{node.name}</TableCell>
                                <TableCell>
                                  <Chip label={node.type} size="small" />
                                </TableCell>
                              </TableRow>
                            ))}
                          </TableBody>
                        </Table>
                      </Grid>
                    </Grid>
                  </>
                ) : (
                  <Alert severity="info">请从左侧选择一个数据资产查看血缘关系</Alert>
                )}
              </Paper>
            </Grid>
          </Grid>
        </TabPanel>

        {/* 搜索 */}
        <TabPanel value={tabValue} index={2}>
          <Box sx={{ display: 'flex', gap: 1, mb: 2 }}>
            <TextField
              fullWidth
              placeholder="搜索数据字典..."
              value={searchKeyword}
              onChange={(e) => setSearchKeyword(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
            />
            <Button variant="contained" startIcon={<SearchIcon />} onClick={handleSearch}>
              搜索
            </Button>
          </Box>

          {searchResults.length > 0 && (
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>字段名</TableCell>
                  <TableCell>业务名称</TableCell>
                  <TableCell>业务定义</TableCell>
                  <TableCell>来源</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {searchResults.map((dict, index) => (
                  <TableRow key={index}>
                    <TableCell>{dict.name}</TableCell>
                    <TableCell>{dict.business_name}</TableCell>
                    <TableCell>{dict.business_definition}</TableCell>
                    <TableCell>{dict.source_table}.{dict.source_column}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </TabPanel>
      </Card>

      {/* 数据字典详情对话框 */}
      <Dialog open={detailDialogOpen} onClose={() => setDetailDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>数据字典详情</DialogTitle>
        <DialogContent>
          {selectedDict && (
            <Grid container spacing={2}>
              <Grid item xs={6}>
                <Typography variant="subtitle2" color="textSecondary">技术信息</Typography>
                <Typography>字段名: {selectedDict.name}</Typography>
                <Typography>数据类型: {selectedDict.data_type}</Typography>
                <Typography>来源表: {selectedDict.source_table}</Typography>
                <Typography>来源列: {selectedDict.source_column}</Typography>
              </Grid>
              <Grid item xs={6}>
                <Typography variant="subtitle2" color="textSecondary">业务信息</Typography>
                <Typography>业务名称: {selectedDict.business_name}</Typography>
                <Typography>业务定义: {selectedDict.business_definition}</Typography>
                <Typography>责任人: {selectedDict.owner}</Typography>
                <Typography>分类: {selectedDict.classification}</Typography>
              </Grid>
              <Grid item xs={12}>
                <Typography variant="subtitle2" color="textSecondary">标签</Typography>
                <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                  {selectedDict.tags.map((tag, i) => (
                    <Chip key={i} label={tag} size="small" />
                  ))}
                </Box>
              </Grid>
            </Grid>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDetailDialogOpen(false)}>关闭</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

const TabPanel: React.FC<{ value: number; index: number; children: React.ReactNode }> = ({
  value,
  index,
  children,
}) => (
  <div hidden={value !== index}>
    {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
  </div>
);

export default MetadataManagement;