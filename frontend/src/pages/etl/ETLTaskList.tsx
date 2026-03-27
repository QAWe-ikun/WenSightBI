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
  Alert,
  LinearProgress,
  Grid,
  Paper,
} from '@mui/material';
import {
  PlayArrow as PlayIcon,
  Stop as StopIcon,
  Refresh as RefreshIcon,
  Add as AddIcon,
  Visibility as ViewIcon,
} from '@mui/icons-material';

interface ETLTask {
  id: string;
  name: string;
  type: 'full' | 'incremental' | 'realtime';
  status: 'pending' | 'running' | 'success' | 'failed' | 'cancelled';
  source_config: {
    datasource_id: string;
    tables: string[];
  };
  target_config: {
    datasource_id: string;
    table_name: string;
  };
  records_extracted: number;
  records_transformed: number;
  records_loaded: number;
  started_at?: string;
  finished_at?: string;
  duration_seconds?: number;
  error_message?: string;
}

interface ETLTaskListProps {
  onTaskSelect?: (task: ETLTask) => void;
}

export const ETLTaskList: React.FC<ETLTaskListProps> = ({ onTaskSelect }) => {
  const [tasks, setTasks] = useState<ETLTask[]>([]);
  const [loading, setLoading] = useState(false);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [detailDialogOpen, setDetailDialogOpen] = useState(false);
  const [selectedTask, setSelectedTask] = useState<ETLTask | null>(null);
  const [newTask, setNewTask] = useState<Partial<ETLTask>>({
    name: '',
    type: 'incremental',
    source_config: { datasource_id: '', tables: [] },
    target_config: { datasource_id: '', table_name: '' },
  });

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/etl/tasks');
      const data = await response.json();
      setTasks(data);
    } catch (error) {
      console.error('Failed to fetch tasks:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateTask = async () => {
    try {
      const response = await fetch('/api/etl/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newTask),
      });
      if (response.ok) {
        setCreateDialogOpen(false);
        fetchTasks();
      }
    } catch (error) {
      console.error('Failed to create task:', error);
    }
  };

  const handleExecuteTask = async (taskId: string) => {
    try {
      await fetch(`/api/etl/tasks/${taskId}/execute`, { method: 'POST' });
      fetchTasks();
    } catch (error) {
      console.error('Failed to execute task:', error);
    }
  };

  const handleCancelTask = async (taskId: string) => {
    try {
      await fetch(`/api/etl/tasks/${taskId}/cancel`, { method: 'POST' });
      fetchTasks();
    } catch (error) {
      console.error('Failed to cancel task:', error);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'success': return 'success';
      case 'running': return 'primary';
      case 'failed': return 'error';
      case 'pending': return 'warning';
      default: return 'default';
    }
  };

  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'success': return '成功';
      case 'running': return '运行中';
      case 'failed': return '失败';
      case 'pending': return '等待中';
      case 'cancelled': return '已取消';
      default: return status;
    }
  };

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h5">ETL任务管理</Typography>
        <Box>
          <Button
            startIcon={<RefreshIcon />}
            onClick={fetchTasks}
            sx={{ mr: 1 }}
          >
            刷新
          </Button>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => setCreateDialogOpen(true)}
          >
            创建任务
          </Button>
        </Box>
      </Box>

      {loading && <LinearProgress />}

      <Table>
        <TableHead>
          <TableRow>
            <TableCell>任务名称</TableCell>
            <TableCell>类型</TableCell>
            <TableCell>状态</TableCell>
            <TableCell>抽取/转换/加载</TableCell>
            <TableCell>执行时间</TableCell>
            <TableCell>操作</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {tasks.map((task) => (
            <TableRow key={task.id}>
              <TableCell>{task.name}</TableCell>
              <TableCell>
                <Chip
                  label={task.type === 'full' ? '全量' : task.type === 'incremental' ? '增量' : '实时'}
                  size="small"
                />
              </TableCell>
              <TableCell>
                <Chip
                  label={getStatusLabel(task.status)}
                  color={getStatusColor(task.status)}
                  size="small"
                />
              </TableCell>
              <TableCell>
                {task.records_extracted} / {task.records_transformed} / {task.records_loaded}
              </TableCell>
              <TableCell>
                {task.duration_seconds ? `${task.duration_seconds.toFixed(1)}s` : '-'}
              </TableCell>
              <TableCell>
                <Button
                  size="small"
                  startIcon={<ViewIcon />}
                  onClick={() => {
                    setSelectedTask(task);
                    setDetailDialogOpen(true);
                  }}
                >
                  详情
                </Button>
                {task.status === 'pending' && (
                  <Button
                    size="small"
                    color="primary"
                    startIcon={<PlayIcon />}
                    onClick={() => handleExecuteTask(task.id)}
                  >
                    执行
                  </Button>
                )}
                {task.status === 'running' && (
                  <Button
                    size="small"
                    color="error"
                    startIcon={<StopIcon />}
                    onClick={() => handleCancelTask(task.id)}
                  >
                    取消
                  </Button>
                )}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>

      {/* 创建任务对话框 */}
      <Dialog open={createDialogOpen} onClose={() => setCreateDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>创建ETL任务</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="任务名称"
                value={newTask.name}
                onChange={(e) => setNewTask({ ...newTask, name: e.target.value })}
              />
            </Grid>
            <Grid item xs={12}>
              <FormControl fullWidth>
                <InputLabel>任务类型</InputLabel>
                <Select
                  value={newTask.type}
                  onChange={(e) => setNewTask({ ...newTask, type: e.target.value as any })}
                >
                  <MenuItem value="full">全量加载</MenuItem>
                  <MenuItem value="incremental">增量加载</MenuItem>
                  <MenuItem value="realtime">实时加载</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={6}>
              <TextField
                fullWidth
                label="源数据源ID"
                value={newTask.source_config?.datasource_id}
                onChange={(e) => setNewTask({
                  ...newTask,
                  source_config: { ...newTask.source_config!, datasource_id: e.target.value }
                })}
              />
            </Grid>
            <Grid item xs={6}>
              <TextField
                fullWidth
                label="目标数据源ID"
                value={newTask.target_config?.datasource_id}
                onChange={(e) => setNewTask({
                  ...newTask,
                  target_config: { ...newTask.target_config!, datasource_id: e.target.value }
                })}
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="目标表名"
                value={newTask.target_config?.table_name}
                onChange={(e) => setNewTask({
                  ...newTask,
                  target_config: { ...newTask.target_config!, table_name: e.target.value }
                })}
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateDialogOpen(false)}>取消</Button>
          <Button variant="contained" onClick={handleCreateTask}>创建</Button>
        </DialogActions>
      </Dialog>

      {/* 任务详情对话框 */}
      <Dialog open={detailDialogOpen} onClose={() => setDetailDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>任务详情</DialogTitle>
        <DialogContent>
          {selectedTask && (
            <Grid container spacing={2}>
              <Grid item xs={6}>
                <Paper sx={{ p: 2 }}>
                  <Typography variant="subtitle2" color="textSecondary">基本信息</Typography>
                  <Typography>任务ID: {selectedTask.id}</Typography>
                  <Typography>任务名称: {selectedTask.name}</Typography>
                  <Typography>任务类型: {selectedTask.type}</Typography>
                  <Typography>状态: {getStatusLabel(selectedTask.status)}</Typography>
                </Paper>
              </Grid>
              <Grid item xs={6}>
                <Paper sx={{ p: 2 }}>
                  <Typography variant="subtitle2" color="textSecondary">执行统计</Typography>
                  <Typography>抽取记录: {selectedTask.records_extracted}</Typography>
                  <Typography>转换记录: {selectedTask.records_transformed}</Typography>
                  <Typography>加载记录: {selectedTask.records_loaded}</Typography>
                  <Typography>执行时长: {selectedTask.duration_seconds?.toFixed(1) || '-'}s</Typography>
                </Paper>
              </Grid>
              {selectedTask.error_message && (
                <Grid item xs={12}>
                  <Alert severity="error">{selectedTask.error_message}</Alert>
                </Grid>
              )}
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

export default ETLTaskList;