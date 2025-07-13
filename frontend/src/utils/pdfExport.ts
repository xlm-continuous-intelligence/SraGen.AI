import jsPDF from 'jspdf';

interface ChatMessage {
  id: string;
  content: string;
  isUser: boolean;
  timestamp: string;
  files?: any[];
}

export const canExportPDF = (): boolean => {
  try {
    // Check if jsPDF is available
    return typeof jsPDF !== 'undefined';
  } catch (error) {
    console.error('PDF export not available:', error);
    return false;
  }
};

export const exportChatToPDF = (messages: ChatMessage[], chatTitle: string = 'Chat Export'): void => {
  if (!canExportPDF()) {
    console.error('PDF export is not available');
    return;
  }

  try {
    const doc = new jsPDF();
    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    const margin = 20;
    const maxWidth = pageWidth - 2 * margin;
    
    let yPosition = margin;
    const lineHeight = 7;
    const titleHeight = 15;
    const messageSpacing = 10;

    // Add title
    doc.setFontSize(16);
    doc.setFont('helvetica', 'bold');
    doc.text(chatTitle, margin, yPosition);
    yPosition += titleHeight + 10;

    // Add export timestamp
    doc.setFontSize(10);
    doc.setFont('helvetica', 'normal');
    doc.text(`Exported on: ${new Date().toLocaleString()}`, margin, yPosition);
    yPosition += lineHeight + 15;

    // Process messages
    messages.forEach((message, index) => {
      // Check if we need a new page
      if (yPosition > pageHeight - 40) {
        doc.addPage();
        yPosition = margin;
      }

      // Add role header
      doc.setFontSize(12);
      doc.setFont('helvetica', 'bold');
      const roleText = message.isUser ? 'User' : 'Assistant';
      doc.text(roleText, margin, yPosition);
      yPosition += lineHeight + 3;

      // Add timestamp
      doc.setFontSize(8);
      doc.setFont('helvetica', 'normal');
      doc.text(new Date(message.timestamp).toLocaleString(), margin, yPosition);
      yPosition += lineHeight + 3;

      // Add message content
      doc.setFontSize(10);
      doc.setFont('helvetica', 'normal');
      
      // Clean and wrap text
      const cleanContent = message.content
        .replace(/\*\*(.*?)\*\*/g, '$1') // Remove bold markdown
        .replace(/\*(.*?)\*/g, '$1') // Remove italic markdown
        .replace(/`(.*?)`/g, '$1') // Remove inline code markdown
        .replace(/```[\s\S]*?```/g, '[Code Block]') // Replace code blocks
        .replace(/#{1,6}\s/g, '') // Remove headers
        .trim();

      const lines = doc.splitTextToSize(cleanContent, maxWidth);
      
      // Add each line
      lines.forEach((line: string) => {
        if (yPosition > pageHeight - 20) {
          doc.addPage();
          yPosition = margin;
        }
        doc.text(line, margin, yPosition);
        yPosition += lineHeight;
      });

      // Add files if present
      if (message.files && message.files.length > 0) {
        yPosition += 3;
        doc.setFontSize(9);
        doc.setFont('helvetica', 'italic');
        doc.text(`Files: ${message.files.map(f => f.name || 'Unknown file').join(', ')}`, margin, yPosition);
        yPosition += lineHeight;
      }

      yPosition += messageSpacing;
    });

    // Save the PDF
    const filename = `${chatTitle.replace(/[^a-z0-9]/gi, '_')}_${new Date().toISOString().split('T')[0]}.pdf`;
    doc.save(filename);
    
    console.log('PDF exported successfully:', filename);
  } catch (error) {
    console.error('Error exporting PDF:', error);
    throw new Error('Failed to export PDF');
  }
};
