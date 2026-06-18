// 格式化工具函数

/**
 * 格式化字节数为可读大小
 * @param bytes 字节数
 * @returns 格式化后的字符串，如 "1.5 GB"
 */
export function formatSize(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined) return '未知'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB'
}

/**
 * 格式化 ISO 时间字符串为本地时间
 * @param isoString ISO 格式时间字符串
 * @returns 本地化的时间字符串
 */
export function formatTime(isoString: string | null | undefined): string {
  if (!isoString) return '未知'
  return new Date(isoString).toLocaleString('zh-CN')
}
