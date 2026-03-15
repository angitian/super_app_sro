import os

def bundle_project(project_path, output_file):
    # รายชื่อโฟลเดอร์และไฟล์ที่ต้องการข้าม (เพื่อประหยัดพื้นที่)
    exclude_dirs = {'.git', 'node_modules', '.next', '__pycache__', 'venv', 'env', 'dist', 'build'}
    exclude_files = {'package-lock.json', 'yarn.lock', '.env', 'bundle_project.py', 'research_data.db'}
    allowed_extensions = {'.ts', '.tsx', '.py', '.json', '.sql', '.css'}

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# 🏗️ Master Project Blueprint\n\n")
        f.write("## 📂 1. Directory Structure\n\n```text\n")
        
        # ส่วนที่ 1: สร้างแผนผังโฟลเดอร์
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            level = root.replace(project_path, '').count(os.sep)
            indent = ' ' * 4 * (level)
            f.write(f"{indent}{os.path.basename(root)}/\n")
            sub_indent = ' ' * 4 * (level + 1)
            for file in files:
                if file not in exclude_files:
                    f.write(f"{sub_indent}{file}\n")
        
        f.write("```\n\n## 📄 2. Core Source Code\n\n")

        # ส่วนที่ 2: รวบรวมเนื้อหาไฟล์โค้ดหลัก
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            for file in files:
                if any(file.endswith(ext) for ext in allowed_extensions) and file not in exclude_files:
                    file_path = os.path.join(root, file)
                    rel_path = os.path.relpath(file_path, project_path)
                    
                    f.write(f"### File: `{rel_path}`\n")
                    f.write(f"```{os.path.splitext(file)[1][1:] or 'text'}\n")
                    try:
                        with open(file_path, 'r', encoding='utf-8') as code_f:
                            f.write(code_f.read())
                    except Exception as e:
                        f.write(f"// Error reading file: {e}")
                    f.write("\n```\n\n---\n\n")

    print(f"✅ บันทึกบริบทโปรเจกต์ลงใน {output_file} เรียบร้อยแล้ว!")

if __name__ == "__main__":
    bundle_project(os.getcwd(), 'MASTER_CONTEXT.md')