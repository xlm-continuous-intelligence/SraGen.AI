import json
from fpdf import FPDF
from datetime import datetime
import os

class CustomPDF(FPDF):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.org_name = ""
        self.session_id = ""
    
    def set_header_info(self, org_name, session_id):
        """Set organization name and session ID for header"""
        self.org_name = org_name
        self.session_id = session_id
    
    def header(self):
        """Automatic header for all pages"""
        # Add logo in top left corner
        try:
            self.image('auth-logo.jpg', x=10, y=7, w=25, h=15)
        except:
            # If logo file not found, continue without it
            pass
        
        # Document info in top right
        self.set_font('Arial', 'B', 10)
        self.set_text_color(0, 0, 0)
        self.set_xy(160, 10)
        self.cell(0, 6, f'Doc#: {self.session_id}', 0, 1, 'L')
        self.set_xy(160, 15)
        self.cell(0, 6, 'Rev #: 00', 0, 1, 'L')
        
        # Main title with organization name
        self.set_font('Arial', 'B', 10)
        self.set_text_color(0, 0, 0)
        self.set_xy(10, 12)
        self.cell(0, 8, f'{self.org_name} AUDIT REPORT', 0, 1, 'C')
        
        # Add separator line
        self.ln(5)
        self.set_draw_color(0, 0, 0)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(10)
    
    def footer(self):
        """Automatic footer for all pages"""
        # Position footer at bottom of page
        
        self.set_y(-20)
        
        # Confidential text in center
        self.set_font('Arial', 'B', 11)
        self.set_text_color(0, 0, 0)
        self.cell(0, 10, '--Confidential--', 0, 1, 'C')
        
        # Page numbers in right bottom corner
        # self.set_y(-10)
        self.set_font('Arial', 'B', 11)
        page_num = self.page_no()
        self.cell(0, -10, f'Page {page_num} of {{nb}}', 0, 0, 'R')

class PDFReportGenerator:
    def __init__(self):
        self.pdf = CustomPDF(format='A4')
        self.pdf.set_left_margin(25)  # Adjusted left margin for centered table
        self.pdf.set_right_margin(15)  # Adjusted right margin for centered table
        self.pdf.set_top_margin(40)  # Increased top margin for header
        self.pdf.set_auto_page_break(auto=True, margin=30)
        
        # Rating mapping dictionary
        self.rating_mapping = {
            1: "Critical",
            2: "Major",
            3: "Minor",
            4: "Recommendations",
            5: "Satisfactory"
        }
        
    def add_first_page_content(self, org_name, session_id):
        """Add first page specific content"""
        # Add first page
        self.pdf.add_page()
        
        # Skip header area and add first page content
        self.pdf.ln(40)
        
        # Large centered title
        self.pdf.set_font('Arial', 'B', 18)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.cell(0, 15, f'{org_name} AUDIT REPORT', 0, 1, 'C')
        
        # Effective date section
        self.pdf.ln(20)
        self.pdf.set_font('Arial', 'B', 10)
        self.pdf.cell(0, 0, 'EFFECTIVE DATE: \t' + '_' * 30, 0, 0, 'C')
        self.pdf.set_font('Arial', '', 10)
        # self.pdf.cell(0, 8, '_' * 30, 0, 1, 'L')
        
        # Document info
        self.pdf.ln(5)
        self.pdf.set_font('Arial', 'B', 10)
        self.pdf.cell(0, 8, f'DOCUMENT #: {session_id}', 0, 1, 'C')
        self.pdf.cell(0, 8, 'REV #: 00', 0, 1, 'C')
        
        self.pdf.ln(20)
        
        self.pdf.add_page()
    

    def add_definitions_section(self):
        """Add definitions section explaining rating mappings"""
        # Calculate grey background area for section title
        page_width = 210
        left_margin = 25
        right_margin = 15
        available_width = page_width - left_margin - right_margin
        
        # Set grey background for section title - smaller rectangle just for text height
        self.pdf.set_fill_color(200, 200, 200)  # Grey background
        self.pdf.rect(left_margin, self.pdf.get_y(), available_width, 5, 'F')
        
        # Section title with grey background
        self.pdf.set_font('Helvetica', 'B', 10)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.cell(0, 5, 'DEFINITIONS', 0, 1, 'L')
        self.pdf.ln(5)
        
        # Definitions table
        definitions = [
            ('Critical', 'Classification indicating a significant compliance issue that represents serious risk. Immediate corrective action by the Auditee is required.'),
            ('Major', 'Classification indicating the lack of a quality system, or a significant number of minor observations have occurred in the same area or system. Timely corrective action is required by the Auditee so that unnecessary risks do not continue. This classification also includes items rated as minor in previous audits that have not been corrected.'),
            ('Minor', 'Classification indicating a temporary or isolated failure to meet requirements. Improvements recommended so that unnecessary risks do not occur.'),
            ('Recommendations', 'Suggestions for improvement that may enhance the quality system or operational efficiency.'),
            ('Satisfactory', 'Supplier generally meets requirements. No critical observations were noted. Observations from previous audit have been satisfactorily addressed.')
        ]
        
        # Create definitions table
        self.pdf.set_font('Helvetica', 'B', 10)
        self.pdf.set_fill_color(70, 130, 180)  # Same blue as table header
        self.pdf.set_text_color(255, 255, 255)  # White text
        self.pdf.set_draw_color(255, 255, 255)  # White borders
        
        # Use same table properties as main observations table
        def_col_widths = [35, 137]  # Classification, Definition (same total width as main table)
        def_table_width = sum(def_col_widths)  # 172mm - same as main table
        def_available_width = 210 - 25 - 15  # Page width - margins
        def_center_offset = (def_available_width - def_table_width) / 2
        def_start_x = 25 + def_center_offset
        
        # Table headers
        self.pdf.set_x(def_start_x)
        self.pdf.cell(def_col_widths[0], 8, 'Classification', 1, 0, 'C', True)
        self.pdf.cell(def_col_widths[1], 8, 'Definition', 1, 0, 'C', True)
        self.pdf.ln()
        
        # Reset text color for rows
        self.pdf.set_text_color(0, 0, 0)
        
        # Add definition rows using same logic as main table
        for i, (classification, definition) in enumerate(definitions):
            self.add_definition_row(i + 1, classification, definition, def_col_widths, def_start_x)
        
        self.pdf.ln(5)  # Reduced spacing after definitions table
    
    def add_definition_row(self, item_no, classification, definition, col_widths, start_x):
        """Add a definition row using same logic as main table"""
        # Get mapped text with appropriate wrapping for column widths
        question_lines = [classification]  # Classification text is short, no wrapping needed
        response_lines = self.wrap_text(definition, 88)  # Adjusted for 137mm column
        
        # Calculate row height using same logic as main table
        max_lines = max(len(question_lines), len(response_lines), 1)
        row_height = max(max_lines * 5 + 3, 12)  # Same as main table
        
        # Check if we need a new page (same logic as main table)
        if self.pdf.get_y() + row_height > 240:
            self.pdf.add_page()
            # Re-add section header
            self.pdf.set_fill_color(200, 200, 200)  # Grey background
            self.pdf.rect(25, self.pdf.get_y(), 170, 5, 'F')
            self.pdf.set_font('Helvetica', 'B', 10)
            self.pdf.set_text_color(0, 0, 0)
            self.pdf.cell(0, 5, 'DEFINITIONS', 0, 1, 'L')
            self.pdf.ln(5)
            
            # Re-add table header
            self.pdf.set_font('Helvetica', 'B', 10)
            self.pdf.set_fill_color(70, 130, 180)
            self.pdf.set_text_color(255, 255, 255)
            self.pdf.set_draw_color(255, 255, 255)
            self.pdf.set_x(start_x)
            self.pdf.cell(col_widths[0], 8, 'Classification', 1, 0, 'C', True)
            self.pdf.cell(col_widths[1], 8, 'Definition', 1, 0, 'C', True)
            self.pdf.ln()
            self.pdf.set_text_color(0, 0, 0)
        
        # Store current Y position for multi-line cell alignment
        y_start = self.pdf.get_y()
        
        # Set alternating row background colors (same as main table)
        self.pdf.set_draw_color(255, 255, 255)  # White borders
        self.pdf.set_text_color(0, 0, 0)  # Black text
        
        # Alternating row colors - same pattern as main table
        if item_no % 2 == 1:  # Odd rows (1, 3, 5...)
            self.pdf.set_fill_color(176, 196, 222)  # Light steel blue
        else:  # Even rows (2, 4, 6...)
            self.pdf.set_fill_color(220, 230, 242)  # Very light blue
        
        # Set X position to center the table (same as main table)
        self.pdf.set_x(start_x)
        
        # Classification cell - using same method as main table
        self.pdf.set_xy(self.pdf.get_x(), y_start)
        self.add_multi_line_cell(col_widths[0], row_height, question_lines, True, True)  # Bold for classification
        
        # Definition cell (multi-line) - using same method as main table
        self.pdf.set_xy(self.pdf.get_x(), y_start)
        self.add_multi_line_cell(col_widths[1], row_height, response_lines, True, False)  # Normal for definition
        
        self.pdf.ln(row_height)
    
    def add_observations_header(self):
        """Add Observations section header with grey background"""
        # Calculate grey background area
        page_width = 210
        left_margin = 25
        right_margin = 15
        available_width = page_width - left_margin - right_margin
        
        # Set grey background - smaller rectangle just for text height
        self.pdf.set_fill_color(200, 200, 200)  # Grey background
        self.pdf.rect(left_margin, self.pdf.get_y(), available_width, 5, 'F')
        
        # Add section header text on grey background
        self.pdf.set_font('Helvetica', 'B', 10)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.cell(0, 5, 'OBSERVATIONS', 0, 1, 'L')
        self.pdf.ln(5)
    
    def add_table_header(self):
        """Add table header"""
        self.pdf.set_font('Arial', 'B', 9)
        self.pdf.set_text_color(255, 255, 255)  # White text
        self.pdf.set_fill_color(70, 130, 180)  # Steel blue background
        self.pdf.set_draw_color(255, 255, 255)  # White borders
        
        # Table headers with Rating column increased to 35
        col_widths = [15, 42, 80, 35]  # Item No, Question, Response, Rating
        headers = ['Item No', 'Question', 'Response', 'Rating']
        
        # Calculate table width and center it
        table_width = sum(col_widths)  # 170mm
        page_width = 210
        left_margin = 25  # Reduced from 30 to accommodate wider table
        right_margin = 15  # Reduced from 20 to accommodate wider table
        available_width = page_width - left_margin - right_margin  # 170mm
        
        # Center the table by calculating the starting position
        center_offset = (available_width - table_width) / 2
        start_x = left_margin + center_offset
        
        # Set X position to center the table
        self.pdf.set_x(start_x)
        
        for i, header in enumerate(headers):
            self.pdf.cell(col_widths[i], 8, header, 1, 0, 'C', True)
        
        self.pdf.ln()
        
        # Reset text color to black for table rows
        self.pdf.set_text_color(0, 0, 0)
    
    def add_table_row(self, item_no, question, response, rating):
        """Add a table row with wrapped text"""
        col_widths = [15, 42, 80, 35]  # Rating column increased to 35
        
        # Get mapped rating
        rating_text = self.rating_mapping.get(rating, "Unknown")
        
        # Wrap text for question and response (optimized for better space utilization)
        question_lines = self.wrap_text(question, 25)  # Chars per line for question column
        response_lines = self.wrap_text(response, 50)  # Increased chars per line for response column
        
        # Calculate row height based on max lines (adjusted for better spacing)
        max_lines = max(len(question_lines), len(response_lines), 1)
        row_height = max(max_lines * 5 + 3, 12)  # Minimum row height of 12
        
        # Check if we need a new page
        if self.pdf.get_y() + row_height > 240:
            self.pdf.add_page()
            self.add_table_header()
        
        # Store current Y position for multi-line cell alignment
        y_start = self.pdf.get_y()
        
        # Calculate table width and center it (same as header)
        table_width = sum(col_widths)  # 170mm
        page_width = 210
        left_margin = 25  # Reduced from 30 to accommodate wider table
        right_margin = 15  # Reduced from 20 to accommodate wider table
        available_width = page_width - left_margin - right_margin  # 170mm
        
        # Center the table by calculating the starting position
        center_offset = (available_width - table_width) / 2
        start_x = left_margin + center_offset
        
        # Set X position to center the table
        self.pdf.set_x(start_x)
        
        # Set alternating row background colors
        self.pdf.set_draw_color(255, 255, 255)  # White borders
        self.pdf.set_text_color(0, 0, 0)  # Black text
        
        # Alternating row colors - odd rows lighter, even rows lightest
        if item_no % 2 == 1:  # Odd rows (1, 3, 5...)
            self.pdf.set_fill_color(176, 196, 222)  # Light steel blue
        else:  # Even rows (2, 4, 6...)
            self.pdf.set_fill_color(220, 230, 242)  # Very light blue
        
        # Item No
        self.pdf.set_font('Helvetica', '', 9)
        self.pdf.cell(col_widths[0], row_height, str(item_no), 1, 0, 'C', True)
        
        # Question (multi-line)
        self.pdf.set_xy(self.pdf.get_x(), y_start)
        self.add_multi_line_cell(col_widths[1], row_height, question_lines, True, False)
        
        # Response (multi-line)
        self.pdf.set_xy(self.pdf.get_x(), y_start)
        self.add_multi_line_cell(col_widths[2], row_height, response_lines, True, False)
        
        # Rating
        self.pdf.set_xy(self.pdf.get_x(), y_start)
        self.pdf.set_font('Helvetica', 'B', 9)
        self.pdf.cell(col_widths[3], row_height, rating_text, 1, 0, 'C', True)
        
        self.pdf.ln(row_height)
    
    def add_multi_line_cell(self, width, height, lines, fill=False, bold=False):
        """Add a cell with multiple lines of text with better space utilization"""
        x_start = self.pdf.get_x()
        y_start = self.pdf.get_y()
        
        # Draw cell border with fill if needed
        if fill:
            self.pdf.rect(x_start, y_start, width, height, 'FD')
        else:
            self.pdf.rect(x_start, y_start, width, height)
        
        # Set font for cell content
        if bold:
            self.pdf.set_font('Helvetica', 'B', 9)
        else:
            self.pdf.set_font('Helvetica', '', 9)
        
        # Add text lines with better spacing
        line_height = 5
        padding = 1.5
        
        for i, line in enumerate(lines):
            y_pos = y_start + padding + (i * line_height)
            # Check if line fits within cell height
            if y_pos + line_height <= y_start + height:
                self.pdf.set_xy(x_start + padding, y_pos)
                # Use the full width minus padding for text
                alignment = 'C' if bold else 'L'  # Center for bold (classifications), left for normal
                self.pdf.cell(width - (2 * padding), line_height, line, 0, 0, alignment)
        
        # Move to next column
        self.pdf.set_xy(x_start + width, y_start)
    
    def wrap_text(self, text, max_chars):
        """Wrap text to fit within specified character limit with better distribution"""
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            # Check if adding this word would exceed the limit
            if len(current_line + word) <= max_chars:
                current_line += word + " "
            else:
                # If current line is not empty, add it to lines
                if current_line:
                    lines.append(current_line.strip())
                    current_line = word + " "
                else:
                    # If word is longer than max_chars, break it
                    if len(word) > max_chars:
                        lines.append(word[:max_chars-1] + "-")
                        current_line = word[max_chars-1:] + " "
                    else:
                        current_line = word + " "
        
        if current_line:
            lines.append(current_line.strip())
        
        return lines
    
    def generate_pdf(self, json_file_path, output_file_path):
        """Generate PDF from JSON data"""
        try:
            # Enable page number aliasing
            self.pdf.alias_nb_pages()
            
            # Read JSON file
            with open(json_file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
            
            # Extract data
            session_id = data.get('session_id', 'N/A')
            org_name = data.get('orgName', 'Unknown Organization')
            question_responses = data.get('question_response', [])
            
            # Set header information
            self.pdf.set_header_info(org_name, session_id)
            
            # Add first page content
            self.add_first_page_content(org_name, session_id)
            
            # Add Observations section header
            self.add_observations_header()
            
            # Add table header
            self.add_table_header()
            
            # Add table rows
            for i, qr in enumerate(question_responses, 1):
                question = qr.get('question', 'No question provided')
                response = qr.get('response', 'No response provided')
                rating = qr.get('rating', 5)  # Default to 5 if not provided
                self.add_table_row(i, question, response, rating)
            
            # Add definitions section after observations
            self.pdf.ln(10)  # Add some space
            self.add_definitions_section()
            
            # Save PDF
            self.pdf.output(output_file_path)
            print(f"PDF report generated successfully: {output_file_path}")
            
        except FileNotFoundError:
            print(f"Error: JSON file '{json_file_path}' not found.")
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON format in '{json_file_path}'.")
        except Exception as e:
            print(f"Error generating PDF: {str(e)}")

def main():
    # Initialize PDF generator
    generator = PDFReportGenerator()
    
    # Define file paths
    json_file = "sample_data.json"
    output_file = "organizational_report.pdf"
    
    # Generate PDF
    generator.generate_pdf(json_file, output_file)

if __name__ == "__main__":
    main() 