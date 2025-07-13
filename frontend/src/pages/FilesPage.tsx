import { useState, useEffect } from 'react';
import { FileWithExtractedContent, fileService } from '@/services/fileService';
import Card from '@/components/shared/Card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { extractFileName } from '@/utils/extractFileName';
import { Trash2, Download, FileText, Calendar } from 'lucide-react';

interface FilesProps {
  file: FileWithExtractedContent;
  onDelete: (fileId: string) => void;
  onDownload: (fileId: string, fileName: string) => void;
}

const FileCard: React.FC<FilesProps> = ({ file, onDelete, onDownload }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const previewLength = 300;

  const handleDelete = async () => {
    if (window.confirm(`Are you sure you want to delete "${extractFileName(file.original_name)}"?`)) {
      setIsDeleting(true);
      try {
        await onDelete(file.id);
      } finally {
        setIsDeleting(false);
      }
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getFileType = (mimetype: string) => {
    switch (mimetype) {
      case 'application/pdf':
        return { label: 'PDF', color: 'bg-red-100 text-red-800' };
      default:
        return { label: 'FILE', color: 'bg-gray-100 text-gray-800' };
    }
  };

  const fileType = getFileType(file.mimetype);

  return (
    <div className="bg-white rounded-lg border border-gray-200 shadow-sm hover:shadow-md transition-shadow duration-200">
      {/* Header */}
      <div className="p-6 border-b border-gray-100">
        <div className="flex items-start justify-between">
          <div className="flex items-start space-x-3 flex-1 min-w-0">
            <div className="flex-shrink-0">
              <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                <FileText className="w-5 h-5 text-blue-600" />
              </div>
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="text-lg font-semibold text-gray-900 truncate">
                {extractFileName(file.original_name)}
              </h3>
              <div className="flex items-center space-x-2 mt-1">
                <Badge 
                  variant="secondary" 
                  className={`text-xs px-2 py-1 ${fileType.color}`}
                >
                  {fileType.label}
                </Badge>
                <span className="text-sm text-gray-500">
                  {file.extracted_content ? `${file.extracted_content.length} characters` : 'No content'}
                </span>
              </div>
            </div>
          </div>
          <div className="flex items-center space-x-2 ml-4">
            <Button
              variant="outline"
              size="sm"
              onClick={() => onDownload(file.id, extractFileName(file.original_name))}
              className="flex items-center space-x-1"
            >
              <Download className="w-4 h-4" />
              <span>Download</span>
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={handleDelete}
              disabled={isDeleting}
              className="flex items-center space-x-1 text-red-600 hover:text-red-700 hover:bg-red-50"
            >
              <Trash2 className="w-4 h-4" />
              <span>{isDeleting ? 'Deleting...' : 'Delete'}</span>
            </Button>
          </div>
        </div>
        
        {/* File Details */}
        <div className="mt-4 p-3 bg-gray-50 rounded-md">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
            <div>
              <span className="font-medium text-gray-700">File ID:</span>
              <span className="ml-2 font-mono text-gray-600 text-xs">{file.id}</span>
            </div>
            <div>
              <span className="font-medium text-gray-700">Type:</span>
              <span className="ml-2 text-gray-600">{file.mimetype}</span>
            </div>
            {file.session_id && (
              <div>
                <span className="font-medium text-gray-700">Session:</span>
                <span className="ml-2 font-mono text-gray-600 text-xs">{file.session_id}</span>
              </div>
            )}
            {file.request_id && (
              <div>
                <span className="font-medium text-gray-700">Request:</span>
                <span className="ml-2 font-mono text-gray-600 text-xs">{file.request_id}</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Content Preview */}
      {file.extracted_content && (
        <div className="p-6">
          <div className="flex items-center justify-between mb-3">
            <h4 className="text-sm font-medium text-gray-900">Extracted Content</h4>
            {file.extracted_content.length > previewLength && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => setIsExpanded(!isExpanded)}
                className="text-xs"
              >
                {isExpanded ? 'Show less' : 'Show more'}
              </Button>
            )}
          </div>
          <div className="bg-gray-50 rounded-md p-4 max-h-96 overflow-y-auto">
            <div className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">
              {isExpanded || file.extracted_content.length <= previewLength
                ? file.extracted_content
                : file.extracted_content.substring(0, previewLength) + '...'}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

const FilesPage: React.FC = () => {
  const [files, setFiles] = useState<FileWithExtractedContent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deleteSuccess, setDeleteSuccess] = useState<string | null>(null);

  const fetchFiles = async () => {
    try {
      setLoading(true);
      setError(null);
      const filesData = await fileService.getFilesWithExtractedContent();
      setFiles(filesData);
    } catch (err) {
      setError('Failed to fetch files');
      console.error('Error fetching files:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFiles();
  }, []);

  const handleDelete = async (fileId: string) => {
    try {
      await fileService.deleteFile(fileId);
      setFiles(files.filter(file => file.id !== fileId));
      setDeleteSuccess('File deleted successfully');
      setTimeout(() => setDeleteSuccess(null), 3000);
    } catch (err) {
      setError('Failed to delete file');
      console.error('Error deleting file:', err);
    }
  };

  const handleDownload = async (fileId: string, fileName: string) => {
    try {
      const { url } = await fileService.downloadFile(fileId);
      const link = document.createElement('a');
      link.href = url;
      link.download = fileName;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    } catch (err) {
      setError('Failed to download file');
      console.error('Error downloading file:', err);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex justify-center items-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <div className="text-gray-600">Loading files...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center space-x-3 mb-2">
            <div className="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
              <FileText className="w-5 h-5 text-blue-600" />
            </div>
            <h1 className="text-3xl font-bold text-gray-900">Files</h1>
          </div>
          <p className="text-gray-600">
            Manage your uploaded files and view extracted content from PDFs
          </p>
        </div>

        {/* Success Message */}
        {deleteSuccess && (
          <div className="mb-6 p-4 bg-green-50 border border-green-200 rounded-md">
            <div className="text-green-800 text-sm font-medium">{deleteSuccess}</div>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-md">
            <div className="text-red-800 text-sm font-medium">{error}</div>
            <button
              onClick={() => setError(null)}
              className="text-red-600 hover:text-red-800 text-sm underline mt-1"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Stats */}
        {files.length > 0 && (
          <div className="mb-8 grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-white rounded-lg border border-gray-200 p-4">
              <div className="text-2xl font-bold text-gray-900">{files.length}</div>
              <div className="text-sm text-gray-600">Total Files</div>
            </div>
            <div className="bg-white rounded-lg border border-gray-200 p-4">
              <div className="text-2xl font-bold text-gray-900">
                {files.filter(f => f.extracted_content).length}
              </div>
              <div className="text-sm text-gray-600">With Extracted Content</div>
            </div>
            <div className="bg-white rounded-lg border border-gray-200 p-4">
              <div className="text-2xl font-bold text-gray-900">
                {files.filter(f => f.mimetype === 'application/pdf').length}
              </div>
              <div className="text-sm text-gray-600">PDF Files</div>
            </div>
          </div>
        )}

        {/* Files List */}
        {files.length === 0 ? (
          <div className="text-center py-16 bg-white rounded-lg border border-gray-200">
            <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <FileText className="w-8 h-8 text-gray-400" />
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              No files found
            </h3>
            <div className="text-gray-600 max-w-sm mx-auto">
              Upload a PDF file to see it here with extracted content. Files will appear automatically after upload.
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {files.map((file) => (
              <FileCard
                key={file.id}
                file={file}
                onDelete={handleDelete}
                onDownload={handleDownload}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default FilesPage; 