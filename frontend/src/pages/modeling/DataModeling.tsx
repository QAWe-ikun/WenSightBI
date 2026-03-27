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
  Accordion,
  AccordionSummary,
  AccordionDetails,
  List,
  ListItem,
  ListItemText,
  IconButton,
} from '@mui/material';
import {
  Add as AddIcon,
  ExpandMore as ExpandMoreIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  Code as CodeIcon,
  Storage as StorageIcon,
} from '@mui/icons-material';

interface DimensionTable {
  name: string;
  description: string;
  columns: Column[];
  surrogate_key: string;
  natural_keys: string[];
  is_slowly_changing: boolean;
  scd_type: number;
}

interface FactTable {
  name: string;
  description: string;
  grain: string;
  columns: Column[];
  measures: string[];
  dimension_keys: string[];
}

interface Column {
  name: string;
  data_type: string;
  description: string;
  is_primary_key: boolean;
  is_foreign_key: boolean;
  foreign_key_table?: string;
  foreign_key_column?: string;
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel: React.FC<TabPanelProps> = ({ children, value, index }) => (
  <div hidden={value !== index}>
    {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
  </div>
);

export const DataModeling: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [dimensions, setDimensions] = useState<DimensionTable[]>([]);
  const [facts, setFacts] = useState<FactTable[]>([]);
  const [ddlDialogOpen, setDdlDialogOpen] = useState(false);
  const [ddlContent, setDdlContent] = useState('');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [newTableType, setNewTableType] = useState<'dimension' | 'fact'>('dimension');

  useEffect(() => {
    fetchModels();
  }, []);

  const fetchModels = async () => {
    try {
      const response = await fetch('/api/modeling/models');
      const data = await response.json();
      setDimensions(data.dimensions || []);
      setFacts(data.facts || []);
    } catch (error) {
      console.error('Failed to fetch models:', error);
    }
  };

  const handleGenerateDDL = async () => {
    try {
      const response = await fetch('/api/modeling/ddl');
      const data = await response.json();
      setDdlContent(JSON.stringify(data, null, 2));
      setDdlDialogOpen(true);
    } catch (error) {
      console.error('Failed to generate DDL:', error);
    }
  };

  const handleValidateModel = async () => {
    try {
      const response = await fetch('/api/modeling/validate');
      const data = await response.json();
      if (data.errors && data.errors.length > 0) {
        alert('模型验证失败:\n' + data.errors.map((e: any) => e.message).join('\n'));
      } else {
        alert('模型验证通过！');
      }
    } catch (error) {
      console.error('Failed to validate model:', error);
    }
  };

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h5">数据建模</Typography>
        <Box>
          <Button
            startIcon={<CodeIcon />}
            onClick={handleGenerateDDL}
            sx={{ mr: 1 }}
          >
            生成DDL
          </Button>
          <Button
            variant="outlined"
            onClick={handleValidateModel}
            sx={{ mr: 1 }}
          >
            验证模型
          </Button>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => setCreateDialogOpen(true)}
          >
            新建表
          </Button>
        </Box>
      </Box>

      <Card>
        <Tabs value={tabValue} onChange={(e, v) => setTabValue(v)}>
          <Tab label={`维度表 (${dimensions.length})`} />
          <Tab label={`事实表 (${facts.length})`} />
          <Tab label="模型概览" />
        </Tabs>

        <TabPanel value={tabValue} index={0}>
          {dimensions.map((dim) => (
            <Accordion key={dim.name}>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Box sx={{ display: 'flex', alignItems: 'center', width: '100%' }}>
                  <StorageIcon sx={{ mr: 1 }} />
                  <Typography sx={{ flexGrow: 1 }}>{dim.name}</Typography>
                  <Typography variant="body2" color="textSecondary" sx={{ mr: 2 }}>
                    {dim.description}
                  </Typography>
                  {dim.is_slowly_changing && (
                    <Chip label={`SCD${dim.scd_type}`} size="small" color="primary" />
                  )}
                </Box>
              </AccordionSummary>
              <AccordionDetails>
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>列名</TableCell>
                      <TableCell>数据类型</TableCell>
                      <TableCell>描述</TableCell>
                      <TableCell>约束</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {dim.columns.map((col) => (
                      <TableRow key={col.name}>
                        <TableCell>{col.name}</TableCell>
                        <TableCell>{col.data_type}</TableCell>
                        <TableCell>{col.description}</TableCell>
                        <TableCell>
                          {col.is_primary_key && <Chip label="PK" size="small" color="primary" />}
                          {col.is_foreign_key && (
                            <Chip
                              label={`FK → ${col.foreign_key_table}`}
                              size="small"
                              color="secondary"
                            />
                          )}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </AccordionDetails>
            </Accordion>
          ))}
        </TabPanel>

        <TabPanel value={tabValue} index={1}>
          {facts.map((fact) => (
            <Accordion key={fact.name}>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Box sx={{ display: 'flex', alignItems: 'center', width: '100%' }}>
                  <StorageIcon sx={{ mr: 1 }} />
                  <Typography sx={{ flexGrow: 1 }}>{fact.name}</Typography>
                  <Typography variant="body2" color="textSecondary" sx={{ mr: 2 }}>
                    {fact.description}
                  </Typography>
                  <Chip label={fact.grain} size="small" />
                </Box>
              </AccordionSummary>
              <AccordionDetails>
                <Grid container spacing={2}>
                  <Grid item xs={8}>
                    <Typography variant="subtitle2">列定义</Typography>
                    <Table size="small">
                      <TableHead>
                        <TableRow>
                          <TableCell>列名</TableCell>
                          <TableCell>数据类型</TableCell>
                          <TableCell>约束</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {fact.columns.map((col) => (
                          <TableRow key={col.name}>
                            <TableCell>{col.name}</TableCell>
                            <TableCell>{col.data_type}</TableCell>
                            <TableCell>
                              {col.is_primary_key && <Chip label="PK" size="small" color="primary" />}
                              {col.is_foreign_key && (
                                <Chip
                                  label={`FK → ${col.foreign_key_table}`}
                                  size="small"
                                  color="secondary"
                                />
                              )}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </Grid>
                  <Grid item xs={4}>
                    <Typography variant="subtitle2">度量</Typography>
                    <List dense>
                      {fact.measures.map((m) => (
                        <ListItem key={m}>
                          <ListItemText primary={m} />
                        </ListItem>
                      ))}
                    </List>
                    <Typography variant="subtitle2" sx={{ mt: 2 }}>维度键</Typography>
                    <List dense>
                      {fact.dimension_keys.map((k) => (
                        <ListItem key={k}>
                          <ListItemText primary={k} />
                        </ListItem>
                      ))}
                    </List>
                  </Grid>
                </Grid>
              </AccordionDetails>
            </Accordion>
          ))}
        </TabPanel>

        <TabPanel value={tabValue} index={2}>
          <Grid container spacing={2}>
            <Grid item xs={6}>
              <Paper sx={{ p: 2 }}>
                <Typography variant="h6">模型统计</Typography>
                <Typography>维度表数量: {dimensions.length}</Typography>
                <Typography>事实表数量: {facts.length}</Typography>
              </Paper>
            </Grid>
            <Grid item xs={6}>
              <Paper sx={{ p: 2 }}>
                <Typography variant="h6">模型架构</Typography>
                <Typography variant="body2" color="textSecondary">
                  采用Kimball维度建模方法，支持星型模型和雪花模型
                </Typography>
              </Paper>
            </Grid>
          </Grid>
        </TabPanel>
      </Card>

      {/* DDL对话框 */}
      <Dialog open={ddlDialogOpen} onClose={() => setDdlDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>DDL语句</DialogTitle>
        <DialogContent>
          <TextField
            multiline
            fullWidth
            rows={20}
            value={ddlContent}
            InputProps={{ readOnly: true }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDdlDialogOpen(false)}>关闭</Button>
          <Button variant="contained" onClick={() => navigator.clipboard.writeText(ddlContent)}>
            复制
          </Button>
        </DialogActions>
      </Dialog>

      {/* 创建表对话框 */}
      <Dialog open={createDialogOpen} onClose={() => setCreateDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>新建表</DialogTitle>
        <DialogContent>
          <FormControl fullWidth sx={{ mt: 2 }}>
            <InputLabel>表类型</InputLabel>
            <Select
              value={newTableType}
              onChange={(e) => setNewTableType(e.target.value as any)}
            >
              <MenuItem value="dimension">维度表</MenuItem>
              <MenuItem value="fact">事实表</MenuItem>
            </Select>
          </FormControl>
          {/* 更多表单字段... */}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateDialogOpen(false)}>取消</Button>
          <Button variant="contained">创建</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default DataModeling;