import java.awt.Component;
import java.awt.Container;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.BufferedReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import javax.imageio.ImageIO;
import javax.swing.JTable;
import javax.swing.JScrollPane;
import javax.swing.SwingUtilities;
import javax.swing.Timer;
import org.apache.jmeter.samplers.SampleResult;
import org.apache.jmeter.util.JMeterUtils;
import org.apache.jmeter.visualizers.StatVisualizer;

public class AggregateCapture {
    static List<String> parse(String line) {
        List<String> fields = new ArrayList<>();
        StringBuilder current = new StringBuilder();
        boolean quoted = false;
        for (int i = 0; i < line.length(); i++) {
            char c = line.charAt(i);
            if (c == '"') {
                if (quoted && i + 1 < line.length() && line.charAt(i + 1) == '"') {
                    current.append('"');
                    i++;
                } else {
                    quoted = !quoted;
                }
            } else if (c == ',' && !quoted) {
                fields.add(current.toString());
                current.setLength(0);
            } else {
                current.append(c);
            }
        }
        fields.add(current.toString());
        return fields;
    }

    static JTable table(Container parent) {
        for (Component child : parent.getComponents()) {
            if (child instanceof JTable) return (JTable) child;
            if (child instanceof Container) {
                JTable result = table((Container) child);
                if (result != null) return result;
            }
        }
        return null;
    }

    static void layout(Container parent) {
        parent.doLayout();
        for (Component child : parent.getComponents()) {
            if (child instanceof Container) layout((Container) child);
        }
    }

    public static void main(String[] args) throws Exception {
        JMeterUtils.setJMeterHome(args[0]);
        JMeterUtils.loadJMeterProperties(args[0] + "/bin/jmeter.properties");
        JMeterUtils.setLocale(Locale.ENGLISH);
        JMeterUtils.setProperty("jmeter.gui.refresh_period", "50");
        StatVisualizer[] view = new StatVisualizer[1];
        SwingUtilities.invokeAndWait(() -> view[0] = new StatVisualizer());
        Set<String> labels = new HashSet<>();
        try (BufferedReader reader = Files.newBufferedReader(Path.of(args[1]), StandardCharsets.UTF_8)) {
            List<String> header = parse(reader.readLine());
            Map<String, Integer> columns = new HashMap<>();
            for (int i = 0; i < header.size(); i++) columns.put(header.get(i), i);
            String line;
            while ((line = reader.readLine()) != null) {
                List<String> row = parse(line);
                SampleResult sample = new SampleResult();
                sample.setStampAndTime(Long.parseLong(row.get(columns.get("timeStamp"))), Long.parseLong(row.get(columns.get("elapsed"))));
                String label = row.get(columns.get("label"));
                labels.add(label);
                sample.setSampleLabel(label);
                sample.setSuccessful(Boolean.parseBoolean(row.get(columns.get("success"))));
                sample.setBytes(Long.parseLong(row.get(columns.get("bytes"))));
                sample.setSentBytes(Long.parseLong(row.get(columns.get("sentBytes"))));
                view[0].add(sample);
            }
        }
        SwingUtilities.invokeAndWait(() -> {
            Timer timer = new Timer(50, event -> {
                if (table(view[0]).getRowCount() != labels.size() + 1) return;
                try {
                    view[0].setSize(1540, 420);
                    JTable results = table(view[0]);
                    ((JScrollPane) results.getParent().getParent()).setColumnHeaderView(results.getTableHeader());
                    layout(view[0]);
                    BufferedImage image = new BufferedImage(1540, 420, BufferedImage.TYPE_INT_RGB);
                    Graphics2D graphics = image.createGraphics();
                    view[0].printAll(graphics);
                    graphics.dispose();
                    ImageIO.write(image, "png", Path.of(args[2]).toFile());
                    System.exit(0);
                } catch (Exception exception) {
                    exception.printStackTrace();
                    System.exit(1);
                }
            });
            timer.start();
        });
    }
}
