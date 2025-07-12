import { ChatMessage } from '@/contexts/ChatHistoryContext';

// Enhanced PDF export with jsPDF (requires: npm install jspdf html2canvas)
export const exportChatToPDFAdvanced = async (messages: ChatMessage[], chatTitle: string = 'Chat History') => {
  try {
    // Dynamic import to avoid bundling if not used
    const jsPDF = (await import('jspdf')).default;
    const html2canvas = (await import('html2canvas')).default;
    
    const doc = new jsPDF();
    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    let yPosition = 20;
    
    // Add header
    doc.setFontSize(20);
    doc.text(chatTitle, pageWidth / 2, yPosition, { align: 'center' });
    yPosition += 10;
    
    doc.setFontSize(12);
    doc.text(`Exported on ${new Date().toLocaleString()}`, pageWidth / 2, yPosition, { align: 'center' });
    yPosition += 10;
    
    doc.text(`Total messages: ${messages.length}`, pageWidth / 2, yPosition, { align: 'center' });
    yPosition += 20;
    
    // Add messages
    for (const message of messages) {
      // Check if we need a new page
      if (yPosition > pageHeight - 60) {
        doc.addPage();
        yPosition = 20;
      }
      
      // Add sender
      doc.setFontSize(14);
      doc.setFont('helvetica', 'bold');
      const sender = message.isUser ? 'You' : 'Assistant';
      doc.text(sender, 20, yPosition);
      yPosition += 8;
      
      // Add timestamp
      doc.setFontSize(10);
      doc.setFont('helvetica', 'normal');
      doc.text(new Date(message.timestamp).toLocaleString(), 20, yPosition);
      yPosition += 12;
      
      // Add content
      doc.setFontSize(11);
      const content = message.content || '';
      const lines = doc.splitTextToSize(content, pageWidth - 40);
      
      for (const line of lines) {
        if (yPosition > pageHeight - 40) {
          doc.addPage();
          yPosition = 20;
        }
        doc.text(line, 20, yPosition);
        yPosition += 6;
      }
      
      // Add files if any
      if (message.files && message.files.length > 0) {
        yPosition += 5;
        doc.setFont('helvetica', 'bold');
        doc.text('Files:', 20, yPosition);
        yPosition += 6;
        
        doc.setFont('helvetica', 'normal');
        for (const file of message.files) {
          const fileName = file.original_name || file.internal_name;
          doc.text(`• ${fileName} (${file.mimetype})`, 25, yPosition);
          yPosition += 5;
        }
      }
      
      yPosition += 15; // Space between messages
    }
    
    // Save the PDF
    const filename = `${chatTitle.replace(/[^a-zA-Z0-9]/g, '_')}_${new Date().toISOString().split('T')[0]}.pdf`;
    doc.save(filename);
    
  } catch (error) {
    console.error('Error with advanced PDF export:', error);
    // Fallback to simple export
    const { exportChatToPDF } = await import('./pdfExport');
    exportChatToPDF(messages, chatTitle);
  }
};