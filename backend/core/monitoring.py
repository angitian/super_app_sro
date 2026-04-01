"""
Enhanced Monitoring and Logging System
Provides comprehensive monitoring for the Task Orchestrator
"""

import asyncio
import logging
import json
import psutil
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path

from backend.core.task_manager import task_manager_instance
from backend.core.database.connection import db_manager

# Configure enhanced logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/task_orchestrator.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("MonitoringSystem")

@dataclass
class SystemMetrics:
    """System performance metrics"""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    memory_available: int
    disk_usage_percent: float
    active_tasks: int
    queued_tasks: int
    completed_tasks_today: int
    failed_tasks_today: int
    average_task_duration: float

@dataclass
class TaskMetrics:
    """Task-specific metrics"""
    task_id: str
    task_type: str
    status: str
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration: Optional[float]
    progress: int
    error_message: Optional[str]

class MonitoringSystem:
    """Enhanced monitoring system for task orchestrator"""
    
    def __init__(self):
        self.metrics_history: List[SystemMetrics] = []
        self.task_metrics: Dict[str, TaskMetrics] = {}
        self.alerts: List[Dict] = []
        self.log_file = Path('logs/task_orchestrator.log')
        self.metrics_file = Path('logs/metrics.json')
        
        # Ensure log directory exists
        self.log_file.parent.mkdir(exist_ok=True)
        
        # Configure task-specific loggers
        self.setup_task_loggers()
    
    def setup_task_loggers(self):
        """Setup separate loggers for each task type"""
        self.task_loggers = {
            'research': logging.getLogger("ResearchTasks"),
            'kru_analysis': logging.getLogger("KRUAnalysisTasks"),
            'debate_logic': logging.getLogger("DebateLogicTasks"),
            'edu_assessment': logging.getLogger("EduAssessmentTasks")
        }
        
        # Create file handlers for each task type
        for task_type, task_logger in self.task_loggers.items():
            handler = logging.FileHandler(f'logs/{task_type}_tasks.log')
            handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
            task_logger.addHandler(handler)
            task_logger.setLevel(logging.INFO)
    
    async def start_monitoring(self):
        """Start the monitoring system"""
        logger.info("🔍 Starting enhanced monitoring system")
        
        # Start metrics collection
        import asyncio
        asyncio.create_task(self._metrics_collection_loop())
        asyncio.create_task(self._alert_monitoring_loop())
        asyncio.create_task(self._log_cleanup_loop())
    
    async def _metrics_collection_loop(self):
        """Collect system metrics every 30 seconds"""
        while True:
            try:
                metrics = await self.collect_system_metrics()
                self.metrics_history.append(metrics)
                
                # Keep only last 24 hours of metrics
                cutoff = datetime.now() - timedelta(hours=24)
                self.metrics_history = [m for m in self.metrics_history if m.timestamp > cutoff]
                
                # Save metrics to file
                await self.save_metrics()
                
                await asyncio.sleep(30)  # Collect every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in metrics collection: {e}")
                await asyncio.sleep(60)
    
    async def _alert_monitoring_loop(self):
        """Monitor for alerts and conditions"""
        while True:
            try:
                await self.check_alerts()
                await asyncio.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Error in alert monitoring: {e}")
                await asyncio.sleep(120)
    
    async def _log_cleanup_loop(self):
        """Clean up old log files"""
        while True:
            try:
                await self.cleanup_old_logs()
                # Run once per day
                await asyncio.sleep(86400)
            except Exception as e:
                logger.error(f"Error in log cleanup: {e}")
                await asyncio.sleep(86400)
    
    async def collect_system_metrics(self) -> SystemMetrics:
        """Collect current system metrics"""
        try:
            # System resource metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Task metrics
            active_tasks = len(task_manager_instance.running_tasks)
            queued_tasks = task_manager_instance.task_queue.size()
            
            # Database metrics for today's tasks
            completed_today, failed_today = await self.get_today_task_stats()
            
            # Average task duration (last 24 hours)
            avg_duration = await self.calculate_average_task_duration()
            
            metrics = SystemMetrics(
                timestamp=datetime.now(),
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                memory_available=memory.available,
                disk_usage_percent=disk.percent,
                active_tasks=active_tasks,
                queued_tasks=queued_tasks,
                completed_tasks_today=completed_today,
                failed_tasks_today=failed_today,
                average_task_duration=avg_duration
            )
            
            logger.debug(f"Collected metrics: CPU {cpu_percent}%, Memory {memory.percent}%, Tasks: {active_tasks} active, {queued_tasks} queued")
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
            # Return default metrics on error
            return SystemMetrics(
                timestamp=datetime.now(),
                cpu_percent=0, memory_percent=0, memory_available=0,
                disk_usage_percent=0, active_tasks=0, queued_tasks=0,
                completed_tasks_today=0, failed_tasks_today=0,
                average_task_duration=0
            )
    
    async def get_today_task_stats(self) -> tuple[int, int]:
        """Get today's completed and failed task counts"""
        try:
            today = datetime.now().date()
            
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                # Count completed tasks today
                cursor.execute(
                    """SELECT COUNT(*) as count FROM task_queue 
                       WHERE date(completed_at) = ? AND status = 'completed'""",
                    (today.isoformat(),)
                )
                completed = cursor.fetchone()['count']
                
                # Count failed tasks today
                cursor.execute(
                    """SELECT COUNT(*) as count FROM task_queue 
                       WHERE date(completed_at) = ? AND status = 'failed'""",
                    (today.isoformat(),)
                )
                failed = cursor.fetchone()['count']
                
                return completed, failed
                
        except Exception as e:
            logger.error(f"Error getting today's task stats: {e}")
            return 0, 0
    
    async def calculate_average_task_duration(self) -> float:
        """Calculate average task duration for completed tasks in last 24 hours"""
        try:
            yesterday = datetime.now() - timedelta(days=1)
            
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute(
                    """SELECT AVG(
                       (julianday(completed_at) - julianday(started_at)) * 24 * 60
                       ) as avg_duration FROM task_queue 
                       WHERE completed_at > ? AND status = 'completed'
                       AND started_at IS NOT NULL""",
                    (yesterday.isoformat(),)
                )
                
                result = cursor.fetchone()
                return result['avg_duration'] or 0.0
                
        except Exception as e:
            logger.error(f"Error calculating average task duration: {e}")
            return 0.0
    
    async def check_alerts(self):
        """Check for alert conditions"""
        try:
            if not self.metrics_history:
                return
            
            latest_metrics = self.metrics_history[-1]
            
            # High CPU usage alert
            if latest_metrics.cpu_percent > 90:
                await self.trigger_alert('high_cpu', f"High CPU usage: {latest_metrics.cpu_percent}%")
            
            # High memory usage alert
            if latest_metrics.memory_percent > 90:
                await self.trigger_alert('high_memory', f"High memory usage: {latest_metrics.memory_percent}%")
            
            # High queue size alert
            if latest_metrics.queued_tasks > 10:
                await self.trigger_alert('high_queue', f"High task queue: {latest_metrics.queued_tasks} tasks")
            
            # High failure rate alert
            total_tasks = latest_metrics.completed_tasks_today + latest_metrics.failed_tasks_today
            if total_tasks > 0:
                failure_rate = latest_metrics.failed_tasks_today / total_tasks
                if failure_rate > 0.2:  # 20% failure rate
                    await self.trigger_alert('high_failure_rate', f"High failure rate: {failure_rate:.1%}")
            
        except Exception as e:
            logger.error(f"Error checking alerts: {e}")
    
    async def trigger_alert(self, alert_type: str, message: str):
        """Trigger an alert"""
        alert = {
            'timestamp': datetime.now().isoformat(),
            'type': alert_type,
            'message': message,
            'severity': 'warning'
        }
        
        self.alerts.append(alert)
        
        # Log the alert
        logger.warning(f"ALERT [{alert_type}]: {message}")
        
        # Keep only last 100 alerts
        if len(self.alerts) > 100:
            self.alerts = self.alerts[-100:]
    
    def log_task_event(self, task_id: str, event_type: str, message: str, task_type: str = None):
        """Log a task-specific event"""
        task_logger = self.task_loggers.get(task_type, logger)
        task_logger.info(f"[{task_id}] {event_type}: {message}")
        
        # Also store in task metrics
        if task_id not in self.task_metrics:
            self.task_metrics[task_id] = TaskMetrics(
                task_id=task_id,
                task_type=task_type or 'unknown',
                status='unknown',
                created_at=datetime.now(),
                started_at=None,
                completed_at=None,
                duration=None,
                progress=0,
                error_message=None
            )
        
        # Update task metrics based on event
        if event_type == 'created':
            self.task_metrics[task_id].created_at = datetime.now()
        elif event_type == 'started':
            self.task_metrics[task_id].started_at = datetime.now()
            self.task_metrics[task_id].status = 'running'
        elif event_type == 'completed':
            self.task_metrics[task_id].completed_at = datetime.now()
            self.task_metrics[task_id].status = 'completed'
            if self.task_metrics[task_id].started_at:
                duration = (datetime.now() - self.task_metrics[task_id].started_at).total_seconds()
                self.task_metrics[task_id].duration = duration
        elif event_type == 'failed':
            self.task_metrics[task_id].completed_at = datetime.now()
            self.task_metrics[task_id].status = 'failed'
            self.task_metrics[task_id].error_message = message
        elif event_type == 'progress':
            try:
                self.task_metrics[task_id].progress = int(message)
            except ValueError:
                pass
    
    async def save_metrics(self):
        """Save metrics to file"""
        try:
            metrics_data = {
                'timestamp': datetime.now().isoformat(),
                'system_metrics': [asdict(m) for m in self.metrics_history[-100:]],  # Last 100 metrics
                'task_metrics': {k: asdict(v) for k, v in list(self.task_metrics.items())[-50:]},  # Last 50 tasks
                'alerts': self.alerts[-20:]  # Last 20 alerts
            }
            
            with open(self.metrics_file, 'w') as f:
                json.dump(metrics_data, f, indent=2, default=str)
                
        except Exception as e:
            logger.error(f"Error saving metrics: {e}")
    
    async def cleanup_old_logs(self):
        """Clean up log files older than 7 days"""
        try:
            cutoff_date = datetime.now() - timedelta(days=7)
            
            for log_file in self.log_file.parent.glob('*.log'):
                if log_file.stat().st_mtime < cutoff_date.timestamp():
                    log_file.unlink()
                    logger.info(f"Cleaned up old log file: {log_file}")
                    
        except Exception as e:
            logger.error(f"Error cleaning up logs: {e}")
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get a summary of current metrics"""
        if not self.metrics_history:
            return {}
        
        latest = self.metrics_history[-1]
        
        return {
            'system': {
                'cpu_percent': latest.cpu_percent,
                'memory_percent': latest.memory_percent,
                'disk_usage_percent': latest.disk_usage_percent,
                'active_tasks': latest.active_tasks,
                'queued_tasks': latest.queued_tasks
            },
            'tasks_today': {
                'completed': latest.completed_tasks_today,
                'failed': latest.failed_tasks_today,
                'average_duration': latest.average_task_duration
            },
            'recent_alerts': self.alerts[-5:] if self.alerts else []
        }
    
    def get_task_performance_report(self) -> Dict[str, Any]:
        """Generate task performance report"""
        if not self.task_metrics:
            return {}
        
        # Analyze task performance by type
        performance_by_type = {}
        
        for task_metric in self.task_metrics.values():
            task_type = task_metric.task_type
            
            if task_type not in performance_by_type:
                performance_by_type[task_type] = {
                    'total': 0,
                    'completed': 0,
                    'failed': 0,
                    'average_duration': 0,
                    'durations': []
                }
            
            stats = performance_by_type[task_type]
            stats['total'] += 1
            
            if task_metric.status == 'completed':
                stats['completed'] += 1
                if task_metric.duration:
                    stats['durations'].append(task_metric.duration)
            elif task_metric.status == 'failed':
                stats['failed'] += 1
        
        # Calculate averages
        for task_type, stats in performance_by_type.items():
            if stats['durations']:
                stats['average_duration'] = sum(stats['durations']) / len(stats['durations'])
            stats['success_rate'] = stats['completed'] / stats['total'] if stats['total'] > 0 else 0
            del stats['durations']  # Remove raw durations
        
        return performance_by_type

# Global monitoring instance
monitoring_system = MonitoringSystem()
