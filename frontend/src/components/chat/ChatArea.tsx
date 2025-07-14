import { useState, useEffect, useRef, FC, useMemo } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Info, ExternalLink, Download, Save, FileDown } from 'lucide-react';
import { ORGANIZATION_KEY } from '@/constants/localStorage';

import { websocketService, AgentResponse } from '@/services/websocketService';
import { FileData, fileService } from '@/services/fileService';
import {
  ChatMessage as IChatMessage,
  useChatHistory,
} from '@/contexts/ChatHistoryContext';
import { useSettings } from '@/contexts/SettingsContext';
import { AttachedFile, ChatHistory } from '@/types/chat';
import { exportChatToPDF, canExportPDF } from '@/utils/pdfExport';
import { apiService } from '@/services/apiService';
import { useToast } from '@/hooks/useToast';
import ChatMessage from './ChatMessage';
import ChatInput from './ChatInput';
import { DotsSpinner } from '../DotsSpinner/DotsSpinner';
import { Button } from '../ui/button';

interface ChatAreaProps {
  content: ChatHistory['items'];
  id?: string;
  files: FileData[];
}

const ChatArea: FC<ChatAreaProps> = ({ content, id, files }) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isWaitingForResponse, setIsWaitingForResponse] = useState(false);
  const [sessionId, setSessionId] = useState<string>('');
  const [requestId, setRequestId] = useState<string>('');
  const [isSaving, setIsSaving] = useState(false);
  const [isDownloadingReport, setIsDownloadingReport] = useState(false);
  const [pdfContent, setPdfContent] = useState<string | null>(null);
  const { messages, addMessage, setMessages, chats } = useChatHistory();
  const { activeModel, isModelAvailable, isModelSelected } = useSettings();
  const [uploadedFiles, setUploadedFiles] = useState<
    Record<string, { name: string; type: string; size: number }>
  >({});
  const navigate = useNavigate();
  const toast = useToast();

  const isChatAvailable = useMemo(() => {
    return isModelSelected && isModelAvailable;
  }, [isModelSelected, isModelAvailable]);

  const sortedMessages = useMemo(
    () =>
      [...messages].sort((a, b) => {
        const aDate = a.id.split('-').slice(1).join('-');
        const bDate = b.id.split('-').slice(1).join('-');
        return new Date(aDate).getTime() - new Date(bDate).getTime();
      }),
    [messages],
  );

  const currentChatTitle = useMemo(() => {
    if (id === 'new') return 'New Chat';
    const organizaztion = localStorage.getItem(ORGANIZATION_KEY);
    if(organizaztion)
      return`Audit Conversation for ${organizaztion}`;
    else
      return "Chat History"
  }, [id, ]);

  const setInitialOrganizationMessage = () => {
    const organization = localStorage.getItem(ORGANIZATION_KEY);
    console.log('setInitialOrganizationMessage called:', { organization });
    if (!organization) return;

    const initialMessage: IChatMessage = {
      id: `initial-${Date.now()}`,
      content: `Tell me something about your organization: ${organization}`,
      isUser: true,
      timestamp: new Date().toString(),
      agents_trace: [],
    };
    
    console.log('Setting initial message:', initialMessage);
    setMessages([initialMessage]);
  };

  const handleExportPDF = () => {
    if (messages.length === 0) {
      console.warn('No messages to export');
      return;
    }

    if (!canExportPDF()) {
      console.error('PDF export not supported in this browser');
      return;
    }

    try {
      exportChatToPDF(sortedMessages, currentChatTitle);
    } catch (error) {
      console.error('Error exporting PDF:', error);
    }
  };

  const handleSaveToDB = async () => {
    if (!sessionId) {
      toast.showError('No session ID available to save');
      return;
    }

    if (messages.length === 0) {
      toast.showError('No messages to save');
      return;
    }

    setIsSaving(true);

    try {
      // Convert messages to the format expected by the MongoDB API
      const chatMessages = messages.map(msg => ({
        type: msg.isUser ? 'question' : 'answer',
        message: msg.content,
        timestamp: new Date(msg.timestamp).toISOString()
      }));

      // Send each message to the chat API
      for (const chatMessage of chatMessages) {
        const chatRequest = {
          session_id: sessionId,
          chat: {
            type: chatMessage.type,
            message: chatMessage.message
          }
        };

        // Add chat message to MongoDB server
        await fetch('http://localhost:10000/chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(chatRequest),
        });
      }

      // Now save the session to database
      const saveResponse = await fetch(`http://localhost:10000/chat/${sessionId}/save`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        mode: 'cors',
      });
      console.log(saveResponse);

      if (!saveResponse.ok) {
        throw new Error('Failed to save chat session');
      }

      const saveResult = await saveResponse.json();
      console.log("save result")
      console.log(saveResult);
      // Store PDF content if generated
      if (saveResult.pdf_generated && saveResult.pdf_content) {
        setPdfContent(saveResult.pdf_content);
      }
      
      const pdfStatus = saveResult.pdf_generated ? " and PDF report generated" : "";
      toast.showSuccess(`Successfully saved ${saveResult.saved_count ?? 0} messages to database${pdfStatus}`);
      
    } catch (error) {
      console.error('Error saving to database:', error);
      toast.showError('Failed to save chat to database');
    } finally {
      setIsSaving(false);
    }
  };

  const handleDownloadReport = () => {
    if (!pdfContent) {
      toast.showError('No PDF report available. Please save first to generate report.');
      return;
    }

    setIsDownloadingReport(true);

    try {
      // Get organization name from localStorage
      const organization = localStorage.getItem(ORGANIZATION_KEY) || 'Organization';
      
      // Convert base64 to blob
      const byteCharacters = atob(pdfContent);
      const byteNumbers = new Array(byteCharacters.length);
      for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
      }
      const byteArray = new Uint8Array(byteNumbers);
      const blob = new Blob([byteArray], { type: 'application/pdf' });
      
      // Create download link
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.style.display = 'none';
      a.href = url;
      a.download = `AuditReport_for_${organization.replace(' ', '_')}.pdf`;
      
      // Add to DOM, click, and remove
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      
      // Clean up
      window.URL.revokeObjectURL(url);
      
      toast.showSuccess('Report downloaded successfully');
      
    } catch (error) {
      console.error('Error downloading report:', error);
      toast.showError('Failed to download report');
    } finally {
      setIsDownloadingReport(false);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleFileUpload = async (file: File): Promise<AttachedFile> => {
    setIsUploading(true);
    try {
      const fileId = await fileService.uploadFile(file);
      // Store file metadata
      setUploadedFiles(prev => ({
        ...prev,
        [fileId]: {
          name: file.name,
          type: file.type,
          size: file.size,
        },
      }));
      // Return object with id and name
      return { id: fileId, name: file.name };
    } catch (error) {
      throw error;
    } finally {
      setIsUploading(false);
    }
  };

  const handleSendMessage = async (content: string, files?: string[]) => {
    if (id === 'new') {
      await websocketService.connect();
    } else if (id) {
      await websocketService.connect(id);
    }

    // Add user message
    const newUserMessage: IChatMessage = {
      id: Date.now().toString(),
      content,
      isUser: true,
      timestamp: new Date().toString(),
      agents_trace: [],
      files: files?.map(fileId => ({
        id: fileId,
        session_id: sessionId || '',
        request_id: requestId || '',
        original_name: uploadedFiles[fileId]?.name || fileId,
        mimetype: uploadedFiles[fileId]?.type || '',
        internal_id: fileId,
        internal_name: fileId,
        from_agent: false,
      })),
    };

    const messageToSend = {
      message: content,
      llm_name: activeModel?.name,
      provider: activeModel?.provider,
      ...(files && { files: files }),
    };

    addMessage(newUserMessage);
    setIsWaitingForResponse(true);
    websocketService.sendMessage(messageToSend);
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    const convertMessagesWithFiles = async () => {
      console.log('convertMessagesWithFiles called:', { 
        id, 
        contentLength: content.length,
        messagesLength: messages.length 
      });
      
      // Get organization from localStorage
      const organization = localStorage.getItem(ORGANIZATION_KEY);
      
      if (content.length === 0) {
        console.log('Content length is 0, checking for new chat');
        // If no content and we have organization info, add the initial message
        if (organization && id === 'new') {
          console.log('Calling setInitialOrganizationMessage from convertMessagesWithFiles');
          setInitialOrganizationMessage();
        }
        return;
      }

      const convertedMessages = await Promise.all(
        content.map(async (item, index) => {
          const isUser = item.sender_type === 'user';
          const parsedContent = !isUser && JSON.parse(item.content);
          const text = parsedContent?.response ?? item.content;
          const trace = parsedContent?.agents_trace || [];

          const utcFixed = item.created_at.split('.')[0] + 'Z';
          const timestamp = new Date(utcFixed).toString();

          const requestId = item.request_id;
          const matchingFiles = files.filter(
            file => file.request_id === requestId,
          );

          let fileDetails = undefined;
          if (matchingFiles.length > 0 && isUser) {
            const fileMetadataList = await Promise.all(
              matchingFiles.map(file =>
                fileService.getFileMetadata(file.file_id),
              ),
            );
            fileDetails = fileMetadataList.map(meta => ({
              id: meta.id,
              session_id: meta.session_id,
              request_id: meta.request_id,
              original_name: meta.original_name,
              mimetype: meta.mimetype,
              internal_id: meta.internal_id,
              internal_name: meta.internal_name,
              from_agent: meta.from_agent,
              created_at: meta.created_at,
              size: meta.size,
            }));
          }

          return {
            id: `${index}-${item.created_at}`,
            content: text,
            isUser,
            timestamp,
            agents_trace: trace,
            requestId,
            files: fileDetails,
          };
        }),
      );

      // Add organization intro message to existing chats if organization exists
      if (organization && convertedMessages.length > 0) {
        const orgMessage: IChatMessage = {
          id: `org-intro-${Date.now()}`,
          content: `Tell me something about your organization: ${organization}`,
          isUser: true,
          timestamp: new Date(convertedMessages[0].timestamp).toString(),
          agents_trace: [],
        };
        setMessages([orgMessage, ...convertedMessages]);
      } else {
        setMessages(convertedMessages);
      }
    };

    convertMessagesWithFiles();
  }, [content, files, setMessages, id]);

  useEffect(() => {
    const handleWebSocketMessage = (response: AgentResponse) => {
      if (response.type === 'agent_response') {
        setIsWaitingForResponse(false);
        setSessionId(response.response.session_id);
        setRequestId(response.response.request_id);
        const newMessage: IChatMessage = {
          id: response.response.request_id || Date.now().toString(),
          content: response.response.response.response,
          isUser: false,
          timestamp: new Date().toString(),
          executionTime: response.response.execution_time.toString(),
          sessionId: response.response.session_id,
          requestId: response.response.request_id,
          isError: !response.response.response.is_success,
          agents_trace: response.response.response.agents_trace,
          files: response.response.files,
        };
        addMessage(newMessage);
      }

      if (id === 'new' && response.response.session_id) {
        navigate(`/chat/${response.response.session_id}`);
      }
    };

    websocketService.addMessageHandler(handleWebSocketMessage);

    return () => {
      websocketService.removeMessageHandler(handleWebSocketMessage);
    };
  }, [messages.length, addMessage]);

  // Handle navigation to new chat - set initial message regardless of content
  useEffect(() => {
    console.log('New chat useEffect triggered:', { id, messagesLength: messages.length });
    if (id === 'new') {
      console.log('Setting initial organization message');
      setInitialOrganizationMessage();
    }
  }, [id, messages.length]);

  // Auto-save to MongoDB every 30 seconds if there are messages and a session ID
  useEffect(() => {
    if (!sessionId || messages.length === 0) return;

    const autoSaveInterval = setInterval(() => {
      if (!isSaving && sessionId && messages.length > 0) {
        handleSaveToDB();
      }
    }, 6000000); // 30 seconds

    return () => clearInterval(autoSaveInterval);
  }, [sessionId, messages.length, isSaving]);

  return (
    <div className="flex flex-col h-full relative">
      {/* Header with Save, Download Report, and Export PDF Buttons */}
      {messages.length > 0 && (
        <div className="flex justify-between items-center p-4 border-b bg-white">
          <h2 className="text-lg font-semibold text-gray-800">{currentChatTitle}</h2>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={handleSaveToDB}
              disabled={isWaitingForResponse || isSaving || !sessionId}
              className="flex items-center gap-2"
            >
              <Save size={16} />
              {isSaving ? 'Saving & Generating...' : 'Save & Generate Report'}
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={handleDownloadReport}
              disabled={isWaitingForResponse || isDownloadingReport || !pdfContent}
              className="flex items-center gap-2"
            >
              <FileDown size={16} />
              {isDownloadingReport ? 'Downloading...' : 'Download Report'}
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={handleExportPDF}
              disabled={isWaitingForResponse || !canExportPDF()}
              className="flex items-center gap-2"
            >
              <Download size={16} />
              Export PDF
            </Button>
          </div>
        </div>
      )}
      
      {/* Chat messages area */}
      <div className="flex-1 space-y-12 p-4">
        {messages.length !== 0 &&
          sortedMessages.map(message => (
            <ChatMessage
              key={message.id}
              id={message.id}
              content={message.content}
              isUser={message.isUser}
              timestamp={message.timestamp}
              sessionId={message.sessionId}
              requestId={message.requestId}
              agents_trace={message.agents_trace}
              files={message.files}
            />
          ))}
        {isWaitingForResponse && (
          <div className="flex justify-start py-4">
            <DotsSpinner />
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
      {/* Chat input area */}
      {!isChatAvailable && (
        <div className="h-full flex justify-center items-center">
          <div className="w-[318px] py-6 px-4 rounded-xl bg-primary-white text-center">
            <span className="flex items-center justify-center w-10 h-10 mx-auto mb-4 rounded bg-badge-brown-light">
              <Info
                size={20}
                className="rotate-180 fill-badge-brown-dark stroke-badge-brown-light"
              />
            </span>
            <p className="mb-2 text-lg font-bold">Action Required</p>
            <p className="mb-4 font-medium text-text-secondary">
              Add settings and models in Settings page in order to use AgentOS
            </p>
            <Button variant="outline" className="w-[180px]" asChild>
              <Link to="/settings">
                Go to Settings
                <ExternalLink size={16} />
              </Link>
            </Button>
          </div>
        </div>
      )}
      <div className="sticky bottom-0 pb-16 bg-neutral-light p-4">
        {messages.length === 0 && (
          <div
            className={`text-lg font-bold text-center py-6 ${
              !isChatAvailable ? 'opacity-40' : ''
            }`}
          >
            What can I do for you today?
          </div>
        )}
        <ChatInput
          onSendMessage={handleSendMessage}
          isUploading={isUploading}
          onFileUpload={handleFileUpload}
        />
      </div>
    </div>
  );
};

export default ChatArea;
